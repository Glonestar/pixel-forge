# Studio 环境光、法线与循环特效

不依赖指定画风或内置场景。把 `environment` 放到任意 Studio 配方顶层，原有图层先合成，再处理整帧。适合侧视、顶视、等距、透明角色或借用项目自绘 PNG。运行 [示例配方](../templates/env/showcase.json)：

```powershell
& $py "$skill/forge/forge.py" --studio "$skill/templates/env/showcase.json" --out art/env
& $py "$skill/tests/test_env.py"
```

[效果画廊](../examples/env/studio.html)　[夜营动画](../examples/env/embers/preview.gif)　[冬日循环](../examples/env/solstice/preview.gif)　[宝石帧条](../examples/env/gemlight/sheet.png)

![秋夜](../examples/env/embers/first.png)

## 最小用例

```json
{"name":"lantern_glow","size":[96,80],"frames":12,"ms":95,"normal_map":true,
 "layers":[{"type":"solid","color":"#514574"},{"type":"sprite","key":"lantern","at":[48,37],"anchor":"center"}],
 "environment":{"time":"night","ambient":"#adbadf",
  "lights":[{"at":[48,37],"radius":39,"power":1.25,"color":"#ffaf69","flicker":0.17}],
  "shadows":[{"ellipse":[27,62,69,66],"opacity":0.55}],
  "effects":[{"type":"magic","at":[48,37],"width":28,"height":21,"count":15}]}}
```

- 左上角原点，x 向右、y 向下。位置、范围按原生像素，不随着画布尺寸自动缩放。输出 `unlit.png` 是首帧预处理前的图层合成结果；`first.png`、`sheet.png` 是着色后的图。调色板映射在环境之前进行，着色后不保证限色。
- 顶层 `normal_map:true` 另存合成首帧的 `normal.png`（保留原始 Alpha，XYZ 指向右、下、外，平面为 128/128/255）。明度和透明度只是高度近似，不是三维深度。`environment.normal` 可指定同画布自绘法线 PNG 路径作为光照输入，路径相对配方。
- 可从 Python 直接 `pf_env.apply(im, spec, seed, t, base)`，`spec` 为环境对象，`t=i/n`，`base` 为配方目录 Path；`pf_env.normal_map(im)` 返回 RGBA。无文件写入且不改变输入图。

## 叠放与参数

1. **植被** `plants` 数组，每项 `at` 是草坪左端地面，`width`、`height`、`count`、`wind` 控制覆盖、株高、密度与摆幅；`colors` 至少两个由暗到亮的颜色，`flower` 可填点缀花色。植被在季节变色之前绘制。
2. **时节** `season` 取 `spring/summer/autumn/winter`，可用 `foliage` 改目标叶色。按绿色占优筛选，冬季会在横向连续的绿植上沿加雪。绿色衣服也可能变色，不适合按物件精确分类的场景。`time` 可为 `night/dawn/day/dusk`，对应 `0/.25/.5/.75`，也可填小数。`cycle:true` 从该时刻走完整天，缺省静止白天。`ambient` 为乘色，白色保持不变。颜色用 `#RRGGBB` 或 RGB 三元数组。
3. **接触影** `shadows` 数组，每项用 `ellipse:[x1,y1,x2,y2]`、`polygon:[[x,y],...]` 或 `mask:"shadow.png"` 其一，配 `opacity:0..1` 和 `color`。蒙版取同画布 PNG 的 Alpha；完全不透明时取灰度。接触影施加于整个合成图，勿让阴影盖住人物脚面。
4. **动态光与遮挡** `lights` 最多 64 个局部点光，每个含 `at:[x,y]`、`radius`、法线光源高度 `height`、`color`、`power`、`flicker`（建议 0..0.25）、`steps`（亮度级数 1..256）、`dither`（0..1）。`motion:[[0,0],[6,-2],[-4,3]]` 为相对起点的循环偏移，`phase` 错开相位。`blockers` 是遮光多边形数组，例如 `[[[15,12],[19,12],[19,20],[15,20]]]`。边沿向背光方向延伸，灯移动时阴影随动，灯要放在多边形外；`cast:false` 关闭该灯的投影。这是二维遮光，不会自动识别角色、估测透视或追踪移动遮挡物。
5. **粒子** `effects` 数组，每项 `type` 为 `fire`、`smoke` 或 `magic`，`at` 分别为火源、烟口或符文中心，`width`、`height`、`wind`、`count`、`cycles`（建议正整数）和 `colors` 可调。火烟色带按粒子年龄从新到旧；魔法按粒子轮用。它们在光照之后绘制，若要篝火照亮环境，需在火源旁另放点光。粒子可扩展原透明轮廓，灯光本身不改变 Alpha。
6. **水镜** `water:{"y":152,"span":[0,320],"depth":28,"stretch":2,"wave":4,"mix":0.6,"color":"#183850","glint":"#6da0ad"}`。水平水线 y 以下指定矩形替换为不透明水面，`span` 右端不含，默认全宽至画布底。`stretch` 为每行反射采样上方多少行，`wave` 为横向扰动，`mix` 为反射占比，`glint` 为断续高光。只做屏幕空间倒影，不是任意弧形水体模拟。

先检查 `unlit.png` 和 `first.png` 的明暗变化，再检查整张 `sheet.png` 的光斑运动、溢色和边缘。高光过曝先降 `power`，光圈太硬可加 `steps`；透明素材请以 PNG 而非深底 GIF 验收。
