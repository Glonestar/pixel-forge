---
name: pixel-forge
metadata:
  version: "3.0.0"
  requires:
    bins: ["python"]
description: >-
  项目定制优先的像素美术工作台：分析项目需求和参考图，原创轮廓、材质、视角和动作，避免跨项目套模板。支持骨骼 IK、模块化建筑、分层背景、光影法线、四季天气、像素动画编辑、自动质检；把游戏/网页需要的像素风怪物、角色、道具、图标，
  渲染成透明底 PNG 精灵图、多帧动画与配色变体（火/冰/毒/暗），并导出带帧矩形
  与时序的引擎元数据。另含无缝地形贴图（tileable / seamless texture）与 47 块
  自动拼边（autotile / blob tileset / 地形过渡块）生成。
  0 成本、离线、结果确定、可批量。
  当用户要「像素风 / 像素画 / pixel art / pixelated / 复古 RPG 素材 / sprite
  sheet / 精灵图 / 游戏美术资产 / 怪物图鉴 / 待机动画 / 走路帧 / 怪物换皮 /
  无缝贴图 / 平铺地面 / tileable / 地形材质 / autotile / 自动拼边 / 地形过渡 /
  47 块 / 逐像素可控的美术」，或抱怨
  「美工图是前端代码画的、像 div 拼积木、放大就糊、不够精美」并希望换成真正的
  像素画时使用；也用于给已有像素素材做同风格批量扩展、换配色、出动画帧。
  反触发：写实、厚涂、照片级、插画立绘、海报、概念图等需要 AI 生成质感的图像
  → 走 `bailian-gen`（`bl image generate`）。本技能不做扩散模型，只做可控的
  程序化像素渲染。
---

# 像素美术管线（0 成本 / 离线 / 可复现）

## v3 项目优先：正式美术的默认路径

**复用绘制工具，不复用项目造型。** 先读 [项目流程](reference/project.md)。不要先看范例再决定画风。先读用户需求、项目策划和本项目代表性原图，识别已有资产的强项与瓶颈；无依据时写明假设。先确定一项可验证的项目特征，再给同一功能设计两种不同剪影，按实际显示尺寸选型。要求延续原风格时，以原项目为准，不为了求异破坏它。

1. 每个项目独立建 `pixel-forge.style.json`，已有则延续。记录题材、视角、比例、轮廓规则、材质和动作；用项目专属构件/骨架/像素图落实设计。没有同名资产就新画，不能自动退回库中近似素材；不得用换色、翻转、换随机种子冒充原创。跨项目不读取、不写入其他项目的图形库。
2. 用 `--studio <项目配方.json> --project <风格档案.json> --out <独立输出>`。只在用户明确选用、项目已有约定、演示或旧功能测试时允许内置成品。下方所有内置指令和示例均为工具说明，不是交付默认风格。自定义地形走经典算法时也要按本项目设计材质。
3. 选读 [骨骼/IK](reference/rig.md)、[建筑构件](reference/arch.md)、[昼夜光影](reference/env.md)、[离线编辑器](editor/README.md)。复杂需求离开模板，用项目内的 Python 绘制器或逐帧图；不要修改全局技能去记住某个项目的审美。
4. 查 `quality.json`，两轮 `read_image` 目检。看黑白剪影、原生比例和场景融合，不能把通过测试当作美术达标。交付说清定制部分和复用部分。

## v2 Studio：兼容命令与示例

**新项目先用 `load_workspace_dependencies` 获取 Python，读 [Studio 配方手册](reference/studio.md)。** `--studio list` 查素材；`--studio forest,city,room` 出分层场景；`--studio ranger,fox,iso_house` 出透明精灵；`--studio "<skill>/templates/studio/showcase.json" --out art` 出四个完整案例。入口均为 `& "<python>" "<skill>/forge/forge.py"`。不需要 pixelbolt。默认 1×，浏览器开 `<out>/studio.html`。

- 先用 `read_image` 看用户现有素材，确定视角、像素密度、色板、锚点、光向和用途。没有参考图则明确风格假设。原图放原处，输出到独立目录。
- 内置不是选项上限。新题材先在项目内写 JSON：`grid` 精修逐点、`paint` 设计剪影、`png` 接既有图/横条、`nine` 做 UI、`effect` 做粒子。拆前后景，给部件单独的转轴/位移；复杂结构可用项目 Python 生成透明层，再用 `png` 导入统一打包。不要把模板换色当独立造型。
- 要地形拼边、顶视地图或旧怪物变体，走下方经典 CLI。**只有经典模板**受下文 32×32、整块律动、外部合成器等限制。
- 必做两轮目检：看 `first.png` 原尺寸及最近邻放大、`sheet.png` 整组姿势，改完重渲；检查剪影、接触阴影、边缘裁切、材质重复、循环跳变。浏览 GIF 只作预览，透明以 PNG 为准。不能看图须如实说明。

## 经典管线：它解决什么问题

「用前端代码画游戏美术」通常得到的是 `border-radius` 拼出来的色块：没有光源、
没有材质、放大就糊。本技能用一条确定性渲染管线产出**真正的像素画**——每颗像素
都是被计算/指定的，放大 10 倍依然锐利，并且能直接生成精灵表、动画帧和换皮变体。

同一只史莱姆王的对照（左：div 拼块，右：本管线；下面是三只成品与动画帧）：

![三只像素怪物与两帧待机动画](examples/spritesheet_8x.png)

## 快速开始

**1. 拿到带 numpy + Pillow 的 Python。** 调用 `load_workspace_dependencies`，
用返回的 `python` 路径（DSH 自带运行时已含这两个库）；不要假设系统 `python`
装好了。自检：

```powershell
& "<python>" "<skill>/forge/forge.py" --check
```

`--check` 会打印已注册的怪物、可用动画与可用变体，是确认环境最快的方式。

**2. 渲染：**

```powershell
& "<python>" "<skill>/forge/forge.py" --out art
```

常用组合：

```powershell
# 全套 5 个动画
& "<python>" "<skill>/forge/forge.py" --out art --anims all

# 火/冰/毒/暗四套换皮
& "<python>" "<skill>/forge/forge.py" --out art --variants fire,ice,poison,shadow

# 挂项目自己写的怪物
& "<python>" "<skill>/forge/forge.py" --extra .\my_monsters.py --out art
```

`<skill>` 是本技能目录（`skill` 工具报告过 base directory）。

**3. 看图。** 打开 `<out>/gallery.html`（浏览器），或直接看
`<out>/preview/<key>/*.png`。**这一步不能跳过**，见下面的「视觉迭代」。

## 输出约定

| 路径 | 内容 |
|---|---|
| `<out>/monsters/<key>/<anim>_<i>.png` | 34×34 透明底，1× 像素，可直接入引擎 |
| `<out>/monsters/<key>_f0.png`、`_f1.png` | 兼容别名，等价于 idle 的前两帧 |
| `<out>/preview/<key>/<anim>_<i>.png` | 放大预览（给人看，带辉光） |
| `<out>/preview/<key>/<anim>_strip.png` | 该动画的横排条，给 CSS 或引擎用 |
| `<out>/preview/<key>/<anim>.gif` | **会动的预览**，没有引擎时用它看动画 |
| `<out>/spritesheet_1x.png` / `_8x.png` | 整张精灵表，**一行一个动画** |
| `<out>/sheet.json` | 帧矩形 + 每帧时长，直接喂引擎 |
| `<out>/gallery.html` | 图鉴，自动生成 |
| `<out>/manifest.json` | 每个 key 的帧数、尺寸、辉光、配色 |

`<key>` 是怪物名；带变体时是 `<name>@<variant>`，例如 `wraith@ice`。

游戏里放大一律用 `image-rendering: pixelated`（CSS）或 nearest 采样，
**绝对不要**线性插值，否则前功尽弃。

## 动画（v1.1 新增）

| 动画 | 帧数 | 单帧时长 | 动作 |
|---|---|---|---|
| `idle` | 2 | 500ms | 呼吸，纵向压扁 |
| `float` | 4 | 170ms | 悬停上下浮 |
| `walk` | 4 | 130ms | 2px 起落的蹦走 |
| `attack` | 4 | 95ms | 蓄力下沉 → 上挑 |
| `hurt` | 1 | 220ms | 受击压扁 |
| `walk8` | 8 | 65ms | 8 帧版蹦走，带 1px 横摆 |
| `float8` | 8 | 85ms | 8 帧版悬浮 |

```powershell
--anims idle          # 默认，只要待机
--anims walk,attack   # 指定组合
--anims all           # 全部七个
```

**加帧只买到平滑，买不到表现力。** 实测 4 帧 vs 8 帧：8 帧的每一步位移更小，看起来更
柔顺，但动作本身还是"整体上下弹"，因为 32×32 没有可动的手臂腿。想要真正的走路循环、
攻击前摇，得上骨骼（Spine / Godot `Skeleton2D`）。这句话写在这里，是因为"再加几帧
就好了"是这条路上最常见的误判。

### 结构性动画（v1.6 新增）

上面那套是"整块变形"。开宝箱、开门、开抽屉这类**剪影结构会变**的动作，整块变形永远
做不出来——盖子必须真的抬起来。这类走逐帧自定义：

```python
def chest_frame(i):                     # i = 0 .. count-1
    ...
    return img, mask, glow, glow_strength, glow_colour

bestiary.register_frames("chest", chest_frame, anim="open", count=6, ms=90)
```

注册后 `--anims open` 就能出，`--anims all` 也会自动带上它；`sheet.json` 里同样有帧矩形
和时序。完整可跑的例子见 [`templates/chest_open.py`](templates/chest_open.py)。

写这类动画的三个要点：

1. **每个动作自己算剪影，别指望变换。** 宝箱是"箱子 + 内腔"先合好，盖子单独拿出来动。
2. **转轴方向决定手法。** 水平轴（箱盖、书封、井盖）用**旋转**：端点绕铰链扫弧，
   用 `pf.line()` 画粗线，θ 从 0° 扫到 ~64°；竖直轴（门、窗、柜门）用**水平压缩**：
   锚定铰链侧，宽度收缩。用错了会读成"物体在飞"而不是"在转"。
3. **"盖住"必须是严格覆盖。** 闭合帧漏光通常是几何差 0.1px：盖子半厚 1.9 而腔顶距中线
   2.0，`腔 & ~盖` 就非空，辉光从缝里漏出来。闭合帧还要显式把辉光清零，别指望它自然为空。

完整可跑的例子：开宝箱 [`templates/chest_open.py`](templates/chest_open.py)（顶视、压缩），
侧视宝箱 + 木门 [`templates/doors_chests.py`](templates/doors_chests.py)（旋转 / 压缩各一）。

注意：自定义帧会**覆盖**同名动画的程序化版本，但不影响其它动画——`idle` 仍然走
squash，所以宝箱也有呼吸帧。

**顺手加的一个约束**：箱子不会走路。`register(..., anims=["idle", "open"])` 给资产一个
动画白名单，`--anims all` 时会尊重它，不会把 `walk`/`attack` 硬套到宝箱上。

**设计约束要讲清楚**：这套动画是**形体无关**的——靠 squash、位移和起落，而不是
关节摆动。32×32 画不出能读的四肢动作，所以不要指望 `walk` 是真正的迈步循环；
它是「整体起伏」。要真正的走路，得换骨骼驱动（Spine / Godot `Skeleton2D`），
那不是本技能的射程。

动画帧走 `pf.transform()`：最近邻缩放 + 平移，底部中心锚定，**永远落在像素格上**，
不产生半像素位移或插值模糊。

## 配色变体（v1.1 新增）

```powershell
--variants none,fire,ice,poison,shadow
```

变体按 HSL 重写该怪物的全部色带：色相平移、饱和度/明度缩放，并让色相从色带的
暗端到亮端轻微漂移，保留「暗部偏冷、亮部偏暖」的约定。自发光颜色也一起换。

换色只作用于**色带里出现过的颜色**，所以手绘的强调色（宝石、白色高光）会原样
保留——这是有意的。

给新怪物写 `palettes=(...)` 时，把用到的色带**全部**传进去，否则那个材质不会被
变体覆盖。

## 引擎接入：`sheet.json`

```json
{
  "image": "spritesheet_1x.png",
  "cell": [34, 34],
  "frames": [{"name": "wraith@idle_0", "x": 0, "y": 0, "w": 34, "h": 34}],
  "animations": {"wraith@idle": {"frames": ["wraith@idle_0", "wraith@idle_1"], "ms": 500}}
}
```

`cell` 是固定格宽，帧矩形永远对齐网格，所以 Godot/Unity/Phaser 都能直接按
矩形切。`ms` 是单帧时长，乘帧数就是整段时长。

## 静态物品（与怪物同一套管线）

剑、盾、宝箱、金币、药瓶、钥匙、卷轴、UI 图标——都是同一种 designer，只是形状更几何。

**决定成败的一条：形体要匹配 `shade()` 的距离场打光。**

| 物品类型 | 效果 | 要点 |
|---|---|---|
| 方块/机械（宝箱、门、砖、柜） | 好 | 体积感就是盒子本身，`roundness≈0.4` 即可 |
| 圆润小物件（药瓶、壶、币） | 中上 | 圆面别用大 `k`，否则打成面包；币要 `roundness≈0.28` |
| 薄片/盾牌/旗 | 需要手工 | 用逐行锥形 `_taper()` 拼外形，再用 `mask & ~erode(mask,2)` 取边框上色 |
| 金属刃具（剑、斧） | 需要手工 | 距离场给不出金属反光；必须手贴一条暗血槽 + 一条亮刃线 |

**反面教材**：用 `rect` 拼一个方框再平涂内部，出来是一个画框而不是盾牌。薄片类一定
用逐行锥形造剪影。

## 更大的画布

管线本身**尺寸无关**——所有原语都收 `(w, h)`，`ART` 只是个约定。已实测 64×64 走完整
CLI（精灵表格宽自动变成 66，`sheet.json` 的 `cell` 跟着变，不会裁切）。

但要知道两件事：

1. **色阶会自动级联。** `shade()` 现在按画布尺寸自动加阶（`ramp_steps_for()`）：
   32px 6 阶、64px 8 阶、128px 12 阶、256px 16 阶，是把作者给的色带插值展开，
   所以色相走向不变。实测 128px 球体：6 阶是一块块台阶，12 阶才像球。
   想固定阶数就传 `steps=`，想关掉级联就传 `auto_steps=False`。
2. **坐标要全部手改。** 内置三只的坐标是按 32 写死的，`ART=64` 跑会得到一个小人站在
   大空白里。新尺寸要写新的 designer（见 `templates/my_boss.py` 的 64px 示例）。

## 场景图：能拼，但不是场景生成器

`reference/scene.md` 给了一份可运行的合成配方（天空色阶 + 抖动、远山剪影、地面分层、
精灵落位与投影、暗角）。**必须说清楚它的定位**：这是把精灵和手写地形/天光**拼贴**成一张
关卡预览图，不是"给个提示词生成场景"。没有统一光照模型、没有遮挡关系、没有贴图平铺。

需要真正的场景美术 → AI 生图（见 `bailian-gen`）或手绘；或者用 3D 渲染。

## 无缝地形贴图（v1.3 新增）

```powershell
& "<python>" "<skill>/forge/forge.py" --tiles all --tile-size 64 --out art
& "<python>" "<skill>/forge/forge.py" --tiles grass,stone --tile-size 32 --out art
```

内置材质：`grass` 草地、`dirt` 泥土、`stone` 石地、`sand` 沙地、`water` 水面。

| 输出 | 内容 |
|---|---|
| `<out>/tiles/<name>_<size>.png` | 单块无缝贴图 |
| `<out>/tiles/<name>_<size>_3x3.png` | 3×3 平铺预览（看接缝用） |
| `<out>/tiles.json` | 尺寸、是否无缝、接缝比值、色板 |

**为什么单开一个模块而不是复用 `shade()`：** 精灵打光靠距离场，距离场是从 mask 边界
往里长的，模糊还用了边缘 padding——这两件事天生不可能平铺。所以 `tiles.py` 走自己的
路径：噪声在格点上取模环绕、梯度用 `np.roll`、量化逐像素无邻域，从构造上保证接缝为 0。

`seam_ratio` 是自动校验：把环绕边的像素差除以内部相邻像素差，**≈1 就是无缝**，
远超 1 才有接缝。`--tiles` 会逐块打印，`< 1.35` 判为 seamless。

一个实测经验：**太"干净"的材质平铺会露馅**。水面第一版只有 3 个八度，3×3 一看就是
九块复制粘贴；加到 5 个八度并叠一层整数波数的波纹（整数波数才能环绕）之后才散得开。

## 自动拼边（v1.4 新增）

```powershell
& "<python>" "<skill>/forge/forge.py" --autotile grass --tile-size 32 --out art
& "<python>" "<skill>/forge/forge.py" --autotile all --tile-size 32 --out art
```

产出 47 块地形过渡集 + `autotile.json`（含 **256 项掩码映射表**），另附一张拼图演示。

**这是干出来的不是画出来的**：可见区域 = 到缺席边距离 > `band`，再在每个内凹角挖一个
半径 `r_in` 的缺口。相邻两边缺席时凸圆角会自动出现（距离场在角落径向增长）；两边都在
而斜角缺席时才有凹缺口——这一块正是 47 集区别于 16 集的地方。

因为形状只取决于"哪几条边缺席"，旋转/镜像等价的掩码会算出**逐像素相同**的图，所以
生成全部 256 个再按哈希去重，会自然收敛到 47，**不需要手写对称表**（手写对称表是这类
工具最常见的错源）。

拼图时不用判断几何，直接查表：

```python
idx = table[mask_from_grid(grid, x, y)]
```

**多层地形**（v1.5）：`render_layers([(grid, material), ...])` 自下而上叠。关键是每层的
切口里**填下一层的材质**——两层各自内缩 `band` 会空出 10px 黑缝。因为材质是周期平铺的
同一张图，填充与邻格的材质逐像素同相，接起来无缝。只有最上层描边，否则同一道岸线会出现
两条相距 5px 的平行暗线。

**ASCII 地图**（v1.5）：

```powershell
& "<python>" "<skill>/forge/forge.py" --map "<skill>/templates/map_example.txt" --tile-size 32 --out art
```

`w`=水 `s`=沙 `d`=土 `t`=石 `g`=草，`.` 或空格=空。图层按 water → sand → dirt →
stone → grass 自下而上叠。

**去重复感**（v1.5）：底材**永远不变**（变了就破无缝），重复感靠 `decor.py` 按
`(x, y, seed)` 哈希撒小装饰（草丛、花、石子、裂纹、苔、涟漪、波光），只撒在四面都
连通的内陆格上，且离瓦片边至少 3px，免得被切成半个。

> 为什么不直接做"多 seed 材质表"？实测过：换 seed 等于换了一张纹理，两块并排的接缝
> 像素差是内部的 **1.6 倍**，肉眼可见一条断带。等于用"缝"换"重复"，不划算。

引擎侧（Godot 4 terrain / Tiled / Unity RuleTile）的接入见
[`reference/autotile.md`](reference/autotile.md)。

**一条踩过的坑**：`keep` 的边界天然包含瓦片外框，描边若不排除外框，两块相连的瓦片
之间会出现 1px 网格线，整张地图像铺了地砖。描边只画在切口上。

## 分层地图：11 层地形 + 道具（v1.8 新增）

一句话：**本技能出素材和场景清单，pixelbolt 负责合成。** 走 MCP 或 CLI 都行。

```powershell
# 1) 道具：每件一份 pixelbolt 配方（符号网格 + 调色板），可单独改像素
& "<python>" "<skill>/forge/forge.py" --props --out art

# 2) 场景清单：ASCII 地图 + 布局 -> scene.json（11 层 tilemap + 摆放）
& "<python>" "<skill>/forge/forge.py" --scene-map "<skill>/templates/map40.txt" --out art

# 3) 合成（pixelbolt，MCP 或 CLI）
pixel_scene(art/scene.json)   # 或者 MCP 之外的 `pixelbolt scene art/scene.json --image out.png`
```

`--scene-map` 输出的层，从下到上：

| 层 | 是什么 | 谁生成 |
| --- | --- | --- |
| `terrain` | 水/沙/草 三材质 corner autotile，草 4 变体、沙/水各 1 | `ground` 集（3 材质才有变体预算） |
| `road` | 碎石 blob 集，2 个权重变体 | `road` 集 |
| `deep-water` | 全部水面，深蓝 | `deep` 集 |
| `shallow-water` | 离岸 ≤`shelf` 格的浅滩 | BFS 算，不用手画 |
| `tree-shade` | 林缘一带偏暗的草，边界哈希打散 | `grassedge` 集 |
| `forest-floor` | 落叶地 | `forest` 集 |
| `yard` | 建筑周围踩实的土 | `trodden` 集 |
| `scatter-*` | 花草/碎石/涟漪/浪花/裂纹，逐格掷骰 | `detail` 配方 + `rules` |

三个必须知道的约束（都是踩出来的，见 [`reference/scene.md`](reference/scene.md)）：

1. **一份 autotile 配方最多 256 帧。** 4 材质就是 256 块，一个变体都塞不下；3 材质
   (81 块) + 5 个变体 = 86 帧才装得下。所以路面从底层搬出去、单独成层。
2. **变体的帧名必须带 `{variant}`**，而且变体只能改 `fill`——改 `edges`/`round`/terrain
   级 `seed` 会让变体之间的切口错位，编译器会报接缝警告。
3. **混合边界格不会去找不存在的变体帧**，自动退回基础帧。所以变体可以挂整张图，
   不需要区域遮罩（区域换色调会得到直边矩形，已证伪）。

## 中世纪民居：一套参数，8 种房子（v1.9 新增）

```powershell
& "<python>" "<skill>/forge/forge.py" --houses --out art
```

`forge/houses.py` 用参数画**星露谷式**的乡舍：一个大坡屋顶占掉上半身、山墙里嵌一扇小窗、
墙面上两扇带花箱的窗和一扇门、石砌墙裙、屋顶斜面上坐一个石烟囱、门边一盏灯。
少而大的形状 + 一圈深色描边，不靠堆细节。

可调参数：`W` 面宽（36–52px）、`wall_h` 墙高、`roof_h` 屋顶高、`balcony` 层间挑板、
`arch` 门楣、`chimney` 烟囱在屋顶的位置（0–1）、`lantern`、`flowers`。

配色表 `WALLS`（6 种墙色）和 `ROOFS`（4 种屋面）各加一行就多一个变体。

## 三条铁律（都是踩出来的，别重犯）

1. **法线用半球高度场，不要用距离场本身。** 距离场在形体内部梯度为零 → 整块是
   平的，只能靠噪点凑质感，结果是满屏雪花。用 `pf.shade(...)` 默认即可。
2. **`floor` 不能为 0。** 环境光底噪为 0 时暗部一路压到纯黑，下半身糊成一块，
   形体全丢。常用 0.14 ~ 0.24（岩石给高些，幽魂给低些）。
3. **抖动幅度必须极小。** 大面积抖动 = 喷枪噪点，不是像素画。`dither` 默认 0，
   最多给到 0.3，且只在色带交界生效。

## 关于辉光（v1.1 修正）

`pf.finish()` 的 bloom **只混 RGB、alpha 仍是二值**，所以 1× 资产在尊重 alpha 的
引擎里会丢掉辉光。v1.1 改为：预览仍用高斯 bloom，1× 资产改用
`pf.add_glow_halo()`——在描边外侧沿发光源撒**Bayer 抖动的实心像素点**。

- 默认开。`--no-glow-1x` 关掉。
- 光晕半径 1px、只在描边外侧一圈生成，所以不会整圈剪影发光。
- **只对紧凑光源生效**：发光面积超过剪影 20% 时自动跳过。药瓶那种整块液体本身
  已经够亮，给它的整条轮廓镶一圈 1px 点反而像漏火星。眼睛、裂缝这类点光源才有
  光晕。
- 强度来自每个 designer 返回的 `glow_strength`，上限 0.55。

## 加一只新怪物

**不要改技能本体。** 在工程里放一个 `my_monsters.py`，用 `--extra` 挂进来：

```powershell
& "<python>" "<skill>/forge/forge.py" --extra .\my_monsters.py --out art
```

从 `templates/my_monsters.py` 复制骨架。契约只有两条：

- designer 返回 `(img, mask, glow, glow_strength, glow_colour)`
- 模块里定义 `register_monsters(bestiary)`，调 `bestiary.register(name, designer, palettes, info)`

然后按 `reference/recipes.md` 的手感调形体、色带与细节。

## 视觉迭代（决定成品好坏的关键）

渲染管线负责「光」和「材质」，**形体与五官仍然要人（你）看**。标准循环是：

1. 渲染 → 2. `read_image` 看 `preview/<key>/idle_0.png` → 3. 判断问题 → 4. 改参数/贴片 → 回到 1

至少走两轮。经验上第一次出来的东西**一定**会偏。常见症状 → 病因 → 修法见
[`reference/pipeline.md`](reference/pipeline.md) 的「症状速查」。

## 读下去

| 想干什么 | 读哪个 |
|---|---|
| 调光、调色带、调辉光，看懂每个参数 | [`reference/pipeline.md`](reference/pipeline.md) |
| 造新怪物：形体、色带、五官、发光的手感 | [`reference/recipes.md`](reference/recipes.md) |
| 拼一张场景/关卡预览图 | [`reference/scene.md`](reference/scene.md) |
| 地形过渡块接进引擎（Godot/Tiled/Unity） | [`reference/autotile.md`](reference/autotile.md) |
| 复制一个可运行的怪物包骨架（32px） | [`templates/my_monsters.py`](templates/my_monsters.py) |
| 复制一个 64px 大画布的怪物包骨架 | [`templates/my_boss.py`](templates/my_boss.py) |
| 抄一套建筑/植物/宠物/道具的写法（7 件成品） | [`templates/props_pack.py`](templates/props_pack.py) |
| 抄一个结构性动画（开宝箱，6 帧） | [`templates/chest_open.py`](templates/chest_open.py) |
| 抄旋转/压缩两种转轴（侧视宝箱 + 木门） | [`templates/doors_chests.py`](templates/doors_chests.py) |
| 看改了什么、为什么改 | [`CHANGELOG.md`](CHANGELOG.md) |

## 经典怪物模板的边界（不适用于 Studio）

- 经典怪物默认 **32×32 像素风的程序化渲染**。需要 64×64、等距视角、UI 图标时，
  改 `ART` 常量和形体函数即可，管线本身不变。
- 动画是形体无关的整块律动，**不是**关节动画；走路/攻击读的是起伏和节奏。
- 需要写实 / 厚涂 / 立绘 / 照片级质感 → 这不是本技能的能力范围，走
  `bailian-gen`（`bl image generate`）。反过来，扩散模型对**小尺寸像素网格**
  控制力很差（糊边、色板失控），像素风不要用 AI 生图。
