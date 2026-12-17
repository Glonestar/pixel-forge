# Pixel Forge 3.0 · 一项目一套视觉语言

正式项目先用 `load_workspace_dependencies` 取得 Python。先看项目，不先翻样例。读题材、使用场景、目标屏幕与最小显示尺寸；看 2–4 张本项目代表图，优先保留用户认可的部分。不要读取其他无关项目找灵感。新项目允许先提出能解释的设计假设。现有项目若无须重设风格，只做缺项。

## 从用途到形体

- 先回答「如何在游戏中认出它？」并将功能转成剪影线索。比如交通节点可以是跨水长廊、嵌在山壁的升降笼，或者有浮力囊的停靠环，不应一律是尖顶房。缩小到运行尺寸检查。先画两个方向的结构草稿，选择符合世界规则的一种，再批量扩展。同一项目的重复物件应共享视觉语法，不要求同项目内刻意求异。
- 给项目定下物体大小关系、镜头角度、光向、暗部色相、材质边缘、描边厚度、装饰母题、动作节奏、不能使用的元素。把这些决定落实在本地的像素网格、绘制路径、构件、骨骼或 PNG，不要只填文字。先出一张能代表项目的组合稿，用 `read_image` 看图、修改并复查。
- 不把某个项目的色板/角色存回全局模板。无内置风格可用时，采用 `paint/grid/png` 或项目自己的 Python 生成器。统一的是导出协议，不是美术风格。若用户点名复用，显式登记。

## 项目文件

在项目的美术配方目录建 `pixel-forge.style.json`（已有则先读，不覆盖）。输入 `--studio` 指向同目录 JSON 配方会自动识别，其他目录用 `--project <档案路径>`。命令行直出预设属于演示，不自动向上级查找，不污染其他项目。输出在 `<out>/<id>/<name>/`。示例：

```json
{
 "id":"paper_port", "size":[16,16],
 "brief":"港口海图，远处也能读清", "view":"正面，16px，单像素边",
 "silhouette":"三角顶，阶梯塔身，厚礁石", "materials":"双色木刻", "motion":"短促信号",
 "colors":{"ink":"#29506a","paper":"#f8df9c"}, "tokens":{"origin":[8,8]},
 "assets":{"mark":{"type":"grid","rows":[".i.","ipi","iii"],"colors":{"i":"$ink","p":"$paper"}}},
 "quality":{"max_colors":2,"margin":1,"floor_drift":1,"similarity":0.9}
}
```

配方 `{"name":"mark","layers":[{"asset":"mark","at":"$origin","anchor":"center"}]}`。名称用 ASCII 英数、下划线或短横线。六个文字字段必填，文字是给设计者的约束，不会自动变成几何。`colors` 是色值词典；`tokens` 可放数字、坐标、路径等，`$名字` 整值替换一次，不执行代码。`assets` 是项目局部图层表，可写对象或相对档案目录的 JSON 图层文件。配方内同名属性覆盖一层，不深合并。档案资产的顶层 `file` 相对档案；配方的 `file`、蓝图和嵌套路径以配方目录为准，蓝图内部相对蓝图。可加 `environment` 作为项目默认值，配方可用空对象关闭。

默认拒绝预制背景、角色、内置住宅、整套示例骨骼和默认 UI 面板。明确需要时逐项添加 `allow_presets`，如 `["world:snow","sprite:fox","rig:human","architecture:fjord","part:fjord.base"]`（零件名按实际库填写）。不要为了让命令通过而自动放开全部。通用形状与算法不受限。项目模式不是防复制工具，不会判断输入 PNG 的著作权或替你理解世界观。

## 质量与差异验证

`quality.json` 给出首帧可见颜色数与主色、主色到项目色值的平均 RGB 距离、唯一帧数、帧间可见像素变化比例（含首尾）、底边变化。`quality.max_distance` 控制主色距离告警；`margin` 边界安全距离；`floor_drift` 仅建议有固定脚底的角色设置。报告不强制拦截飞行动画、故意停帧和特效。空帧另看 `sheet.json` 的 warnings。

可选 `references` 是本项目参考 PNG 路径列表，统计主色作人工比对；`avoid_shapes` 是用户许可使用且要避免复刻的透明 PNG 列表，两者相对档案。首帧轮廓裁去透明边，保持比例归一到 64×64，检测原向及水平镜像的 IoU，默认 ≥0.9 提醒。仅适用于带透明留白、Alpha≥128 有主体的精灵，不对铺满的背景做虚假的相似度判断。比较对象由项目提供，无全局素材追踪。数字仅作提示，风格判断要看图。

## 可复现对照

`templates/projects/beacon.json` 只规定“一个信标，外壳和信号两层”。三份档案各自定义形体与动作；仅用于展示方法，不要作为实际项目默认资产。

```powershell
foreach ($id in 'grove','relay','harbour') {
  & $py "$skill/forge/forge.py" --studio "$skill/templates/projects/beacon.json" --project "$skill/templates/projects/$id.json" --out art
}
& $py -m unittest discover -s "$skill/tests" -p "test_*.py"
```

通用层参数见 [Studio](studio.md)；[骨架](rig.md)、[建筑](arch.md)、[环境](env.md)、[编辑器](../editor/README.md)。有环境处理时，首帧分层重建 `unlit.png`；`first.png`、`sheet.png` 是处理后成图。`--normal-map` 输出首帧处理前的 `normal.png`，不是动态法线帧条。
