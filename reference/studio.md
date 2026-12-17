# Pixel Forge Studio 2.0 | 配方手册

入口是技能目录下的 `forge/forge.py`，不依赖游戏项目。用 `load_workspace_dependencies` 返回的 Python；只需 Pillow、NumPy。PowerShell 示例中将 `$py`、`$skill` 设为本机解释器和技能根目录。

```powershell
& $py "$skill/forge/forge.py" --studio list
& $py "$skill/forge/forge.py" --studio forest,coast,city --size 480x270 --seed 12 --frames 8 --out art/places
& $py "$skill/forge/forge.py" --studio all --out art/catalog
& $py "$skill/forge/forge.py" --studio "$skill/templates/studio/showcase.json" --out art/demo
& $py "$skill/forge/forge.py" --studio fox --palette-from ./reference.png --out art/compare
& $py "$skill/tests/test_studio.py"
```

用独立输出目录。`--studio` 单独使用，不与旧模式、`--extra`、`--anims`、`--variants` 或 `--scale` 混用；`--size` 改画布，不拉伸精灵或重排自定义坐标。`--seed`、`--frames` 覆盖整个批次。场景默认静帧，精灵有各自默认时序；不要给静态素材强加帧数。图层运动以 `phase=i/n` 采样，不重复循环终点。统一调色 `--palette-from` 从非透明像素提取最多 32 色，近似匹配，不会复制参考的形状或笔触。渐透图层混合后颜色可能超出色板。

## 选择构图

- 自然叙事：`forest / coast / snow / desert`。前暗后亮，给角色留出干净的负空间；树冠要有破口，散布不要盖住脚底。
- 室内或地下：`room / cave`。先看光源方向，再给接触点补暗、发光物留亮。室内家具用前后层包围角色，避免悬浮。
- 科幻：`city / space`。压低远景对比，霓虹只给少数路标。移动粒子别抢主体。
- 透明素材：`ranger / robot / fox / pine / inn / iso_house / portal / crystal / lantern / coin / panel`。侧视和等距不要混放。等距格中心可用 `(ox+(i-j)*tileW//2, oy+(i+j)*tileH//2)`，按 i+j 从小到大摆放。
- 新物种、家具、载具、图标：从设计轮廓开始，不必套已有角色。16–24px 用 `grid`；更大剪影用 `paint`，边缘加一两个高光簇。多动作可分成多个命名配方。手绘角色的关节用分层旋转或外部横排帧，不靠整体压扁。
- 顶视地图、无缝地面沿用 `--tiles / --autotile / --map`，生成的 PNG 可作为 `png` 图层。旧 `--scene-map` 是另一种清单，不直接传给 Studio。

## 配方

复制 [四个项目示例](../templates/studio/showcase.json) 到用户项目再修改。UTF-8 JSON，顶层单个对象或数组，后面的图层盖在前面的上面。下例演示把自有横条置于雪谷，文件路径相对输入配方。

```json
{"name":"traveller","size":[320,180],"world":"snow","frames":8,"ms":100,"seed":7,
 "layers":[
   {"type":"paint","ops":[["oval",[86,147,123,152],"#1b264d70"]]},
   {"type":"png","file":"walker.png","strip":8,"at":[104,150],"anchor":"feet"},
   {"type":"effect","key":"snow","count":45}
 ]}
```

- `name`、图层名只用英文数字、短横线、下划线，最多 64 字符，不重名。`size` 是 `[宽,高]`，1..2048；有 `world` 时至少 128×96，建议 16:9。没有 `world` 默认透明。`frames` 1..128、`ms` 10..60000，整组像素预算 16,777,216。`anchor` 顶层为导出锚点 `[x,y]`，默认底部中心边界。`palette` 可指定最多 256 个 RGB 色（如 `["#211930","#e7cc8a"]`）。
- 内置地景以 320×180 绘制，其他尺寸为最近邻重采样，不同宽高比会变形。可先查看 `sheet.json` 的首帧层名（去掉目录、序号及 `.png`），再用顶层 `hide:["flakes"]` 隐藏雪花，或在某个自定义层加 `before:"pines"` 让雪松遮住它。未指定 `before` 时叠在地景之后。
- 图层通用：`name` 可省；`at` 整数坐标，默认左上角 `[0,0]`。`anchor` 可选 `corner/center/feet` 或 `[x,y]`；`flip:true` 水平翻转，`outline` 贴 1px 外描边，`scale` 最近邻整数 1..16，`opacity` 0..255。显式锚点与轴心均以翻转、描边、缩放后的图层左上为原点，溢出画布会裁切。
- `motion:[[0,0],[0,-4]]` 是相对位移关键帧，`angles:[-10,10]` 是逆时针角度关键帧，`pivot:[x,y]` 是图层局部转轴。关键帧匀速插值并回首，建议 `cycles` 用整数；`phase` 给不同部件错峰。没有父子骨骼、IK 或物理模拟。
- `sprite` 用 `key` 选内置；`png` 用 `file` 载入自有 PNG，可加 `strip` 等分横条；`nine` 用 `file` 或 `key`（默认 panel）+ `border` 等宽四边 + 目标 `size` 做九切拉伸。
- `solid` 用 `color` 填充；`paint` 的 `ops` 为 `[笔刷,扁平整数坐标数组,颜色,可选线宽]` 列表，支持 `dot/line/poly/rect/oval`。同层绘制为覆盖，需透明混合就分层。`grid` 用等长字符串 `rows` 和字符到色值的 `colors`，句点代表透明。
- `effect` 的 `key` 取 `rain/snow/leaves/fireflies/stars`，`count` 为粒子数。`seed` 控制随机分布，保持底图一致时动画只变化相位。

## 输出和验收

打开 `studio.html`。每组 `first.png` 是原始首帧；`layers/` 只分解首帧，按 `sheet.json` 的 `first_frame_bottom_to_top` 顺序做标准 alpha 合成。`sheet.png` 为完整 RGBA 多行图集，按 `frames` 的 `x,y,w,h,ms` 切片；渲染器选 nearest，关闭 mipmap。`preview.gif` 仅动画生成，深色底、256 色且时长受 GIF 10ms 精度限制。`recipe.json` 是参数快照，外部图片不会复制，重放需维持相对路径。重复导出以清单为准，不自动删除用户文件。

首轮检查缩略剪影与主要明暗，第二轮在整数倍率检查断点、抖动、接缝和落脚。最后复查整个帧条、首尾差异及层顺序。样张不是成品承诺；复杂新题材仍需设计和修稿，不是自然语言扩散模型。
