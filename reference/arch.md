# Studio · 模块化建筑

用 `type: "architecture"` 合成一栋透明建筑，再交给 Studio 的图层系统定位。内置案例是同一用途的旅舍，不同文明使用不同构件和升级布局，非整图缩放或换色。看[九栋对照图](../examples/arch/compare.png)、[旅舍画廊](../examples/arch/lodges/studio.html)或[无预设的栈桥项目](../examples/arch/pier/studio.html)。

```powershell
& $py "$skill/forge/forge.py" --studio "$skill/templates/arch/lodges.json" --out ./art/lodges
& $py "$skill/forge/forge.py" --studio "$skill/templates/arch/pier.json" --out ./art/pier
& $py "$skill/tests/test_arch.py"
```

`$py` 为工作区 Python，`$skill` 为技能目录。复制 [pier.json](../templates/arch/pier.json) 和 [pier.blueprint.json](../templates/arch/pier.blueprint.json) 到项目再改。建筑层只渲染一张 RGBA，内部构件不会各自导出为动画图层；需要可独立移动或出图的部件请分多个 Studio 层。

## 内置构件与升级

| style | 1 级 | 2 级 | 3 级 |
|---|---|---|---|
| fjord | 木屋 lodge + 龙首山墙 crest | 两侧客房 wing | 新增三座 watch 望楼 |
| oasis | 拱门 hostel + 琉璃穹顶 dome | annex 回廊、palms 棕榈 | terrace 上层、叠穹顶、spire 双塔 |
| orbital | 气闸 pod、antenna 天线 | lab 客舱、array 光伏翼 | 用 halo 导航环替换天线，扩展客舱 |

```json
{"name":"highland","size":[320,180],"world":"snow","layers":[{"type":"architecture","style":"fjord","level":2,"size":[128,128],"at":[145,163],"anchor":"feet"}]}
```

[九栋配方](../templates/arch/lodges.json) 的原生建筑画布为 128×128，底部边界 y=125，底部留 3px。`size` 默认继承整画布，渲染时保持长宽比、最近邻、贴底居中；在大场景里记得给建筑单独指定局部 `size`。内置构件均为 64×76（含透明留白），名字写成 `fjord.crest` 等。每一级保留共用构件的局部坐标；种子仅控制木纹、碎砖等。轨道建筑的服务灯按 t 循环，给顶层配方指定 `frames:3` 即可查看。其他两套是静态建筑。

## 从自有原画或像素网格开始

```json
{"name":"test","size":[64,48],"layers":[{"type":"architecture","style":"custom","native":[64,48],"level":2,
 "colors":{"d":"#302035","l":"#ffeaad"},
 "library":{
  "body":{"size":[42,26],"ops":[["rect",[0,8,41,25],"#945467","d"],["poly",[0,9,21,0,41,9],"#277576","d"]]},
  "window":{"rows":["ddddd","dldld","ddddd","dldld","ddddd"]}},
 "parts":[{"use":"body","at":[32,45]},{"use":"window","at":[20,38],"repeat":[3,12,0],"from":2}]}]}
```

- `blueprint` 指向一份 JSON 对象，路径相对于输入配方。可把 `style/native/level/parts/library/colors/omit` 放进蓝图。图层上的 style、尺寸与级别优先，库与色板按键覆盖，摆放列表接在蓝图后面。用自定义层时 `level` 为 1–99，内置为 1–3；`from/to` 都包含端点。升级不是插值，是按级别选择布局和替换构件。
- `library` 的每项可用 `{"file":"roof.png"}`（相对蓝图所在目录，未用蓝图则相对配方）、`rows`（`.` 透明；单字符对应 `colors`）或 `size + ops`。可直接覆盖内置键，也可用 `omit:["fjord.crest"]` 去掉已有件，再用 `parts` 追加新件。`colors` 只作用于自定义绘制，不会给外部 PNG 或内置画师模块自动换色。
- `ops` 每项 `[笔刷, 整数坐标数组, 色名或十六进制颜色, 可选描边色]`，支持 `rect/oval/poly`，`line` 第四项为线宽，`cut` 清空矩形（第三项给任意有效色）。形体和高光分开画，先检查 1× 剪影再补纹理。
- `parts` 后绘覆盖先绘。`at:[x,y]` 指构件局部 `pivot` 在 **native** 画布的位置，默认 pivot 为 `[宽//2,高]`，`flip:true` 先水平镜像；显式 pivot 以翻转后的左上角为原点。`repeat:[数量,水平步长,垂直步长]` 批量平铺窗户、瓦片等。超出画布会裁切；输出和原生边长 1–2048px，单次重复 1–256，单栋总摆放预算 64 Mi 像素。
- 程序接口：[pf_arch.render(layer, size, seed, t, base)](../forge/pf_arch.py)，`size` 是整画布，`base` 是配方所在目录，`t` 为循环相位。完整结构回归见 [test_arch.py](../tests/test_arch.py)，重绘对照图用 [compare.py](../templates/arch/compare.py)。
