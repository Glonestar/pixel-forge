# pixel-forge

**程序化像素美术管线** —— 用代码把游戏需要的像素风怪物、道具、地形，渲染成可以直接入引擎的透明底 PNG 精灵图、动画帧、无缝贴图与自动拼边地形。

0 成本、完全离线、结果确定、可批量。

![三只内置怪物与两帧待机动画（8× 放大）](examples/spritesheet_8x.png)

> 左起：`slime_king`、`magma_golem`、`wraith`，各两帧 `idle`。每颗像素都是被计算或指定的，放大 10 倍依然锐利。

---

## 它解决什么问题

用前端代码（`border-radius` + 渐变）拼出来的"游戏美术"，本质是一堆色块：没有光源、没有材质、放大就糊。

pixel-forge 走的是另一条路：**一条确定性的渲染管线**。

- 形体由几何原语描述（圆、胶囊、锥形、逐行剪影）
- 光照由**半球高度场**算出的法线决定，而不是平涂
- 色带按 HSL 展开成多级色阶，暗部偏冷、亮部偏暖
- 抖动只出现在色带交界，幅度极小 —— 是像素画，不是喷枪噪点

同样的输入永远得到同样的像素：没有随机 seed，没有网络调用，没有扩散模型。

---

## 特性

| 能力 | 说明 |
|---|---|
| **精灵与图集** | 34×34 透明底 1× 资产，一行一个动画的精灵表 + `sheet.json`（帧矩形 + 时长） |
| **动画** | `idle` / `float` / `walk` / `attack` / `hurt` 五套程序化律动，另有 8 帧版 `walk8` / `float8` |
| **结构性动画** | 开宝箱、开门这类剪影会变的动作，用逐帧回调注册（真旋转 / 水平压缩两种转轴） |
| **配色变体** | `fire` / `ice` / `poison` / `shadow` 四套换皮，按 HSL 重写色带，自发光同步换色 |
| **静态道具** | 剑、盾、宝箱、金币、药瓶、钥匙、卷轴、UI 图标，与怪物同一套管线 |
| **无缝地形贴图** | `grass` / `dirt` / `stone` / `sand` / `water`，构造上保证接缝为 0（附 `seam_ratio` 自检） |
| **47 块自动拼边** | blob / 47-tile autotile 地形过渡集 + 256 项掩码映射表，可多层叠加 |
| **分层地图** | ASCII 地图 → 11 层 tilemap 场景清单（深水 / 浅滩 / 路 / 林缘 / 院落 / 散落物…） |
| **中世纪民居** | 一套参数生成星露谷式乡舍（坡屋顶、山墙窗、花箱、石烟囱、门灯） |
| **引擎友好** | `sheet.json` / `tiles.json` / `autotile.json` 直接喂 Godot、Unity、Phaser、Tiled |

输出全部是**普通 PNG + JSON**，没有私有格式，也没有运行时依赖。

---

## 环境要求

- Python 3.9+
- `numpy`、`Pillow`

```bash
pip install numpy pillow
```

> 在 DeepSeek Harness 里不必自己装：调用 `load_workspace_dependencies` 拿到自带 numpy + Pillow 的解释器路径，用它跑 `forge.py` 即可。

---

## 快速开始

**1. 自检环境**

```bash
python forge/forge.py --check
```

```
  numpy 2.3.5  Pillow 12.3.0  -> ok
  3 monsters registered: slime_king, magma_golem, wraith
  animations: idle=2f, float=4f, walk=4f, attack=4f, hurt=1f, walk8=8f, float8=8f
  variants:   none, fire, ice, poison, shadow
```

**2. 渲染**

```bash
# 默认：三只怪物的待机帧
python forge/forge.py --out art

# 全套动画
python forge/forge.py --out art --anims all

# 火 / 冰 / 毒 / 暗 四套换皮
python forge/forge.py --out art --variants fire,ice,poison,shadow

# 挂上项目里自己写的怪物
python forge/forge.py --extra ./my_monsters.py --out art
```

**3. 看图**

浏览器打开 `art/gallery.html`，或直接看 `art/preview/<key>/*.png`（放大版）与 `*.gif`（动图）。

这一步不要跳过 —— 管线的调整循环是「渲染 → 看图 → 改参数」，通常要走两轮。

---

## 命令速查

| 命令 | 产出 |
|---|---|
| `--out DIR` | 输出目录（默认 `./pixel-art-out`） |
| `--monsters NAME...` | 只渲染指定怪物 |
| `--anims idle,walk,attack,float,hurt,all` | 动画组合（默认 `idle`） |
| `--variants none,fire,ice,poison,shadow` | 配色变体 |
| `--scale 10` | 预览放大倍数 |
| `--no-glow-1x` | 不让 1× 资产烘焙辉光（预览仍有） |
| `--extra FILE` | 挂载项目本地的怪物包 |
| `--tiles grass,dirt,stone,sand,water,all` | 无缝地形贴图（`--tile-size 32/64`） |
| `--autotile grass,all` | 47 块自动拼边地形集 |
| `--map templates/map_example.txt` | ASCII 地图 → 分层 autotile 地形 |
| `--props` | 顶视道具配方（松树 / 阔叶树 / 灌木 / 岩石 / 小屋 / 旅店 / 散布图集） |
| `--houses` | 参数化中世纪民居 |
| `--scene-map FILE` | ASCII 地图 + 布局 → 像素场景清单 |
| `--list` / `--check` | 列出已注册怪物 / 校验依赖 |

---

## 输出约定

| 路径 | 内容 |
|---|---|
| `monsters/<key>/<anim>_<i>.png` | 34×34 透明底，1× 像素，可直接入引擎 |
| `preview/<key>/<anim>.gif` | 动图预览 |
| `preview/<key>/<anim>_strip.png` | 横排动画条 |
| `spritesheet_1x.png` / `_8x.png` | 整张精灵表，一行一个动画 |
| `sheet.json` | 帧矩形 + 每帧时长，直接喂引擎 |
| `gallery.html` | 自动生成的图鉴 |
| `tiles/<name>_<size>.png` / `_3x3.png` | 单块无缝贴图 / 3×3 平铺自检图 |
| `autotile/<name>.png` + `autotile.json` | 47 块地形集 + 256 项掩码映射表 |

游戏里放大画面时，CSS 用 `image-rendering: pixelated`，引擎用最近邻采样。**绝对不要线性插值**，否则前功尽弃。

`sheet.json` 长这样：

```json
{
  "image": "spritesheet_1x.png",
  "cell": [34, 34],
  "frames": [{ "name": "wraith@idle_0", "x": 0, "y": 0, "w": 34, "h": 34 }],
  "animations": {
    "wraith@idle": { "frames": ["wraith@idle_0", "wraith@idle_1"], "ms": 500 }
  }
}
```

---

## 目录结构

```
pixel-forge/
├── SKILL.md              # 技能入口：完整用法与设计约定
├── CHANGELOG.md          # 每一版改了什么、为什么改
├── forge/
│   ├── forge.py          # CLI 入口（所有 -- 开关）
│   ├── pixelforge.py     # 核心：几何原语、色带、距离场打光、变换、导出
│   ├── bestiary.py       # 怪物注册表 + 程序化动画
│   ├── tiles.py          # 无缝地形贴图
│   ├── autotile.py       # 47 块自动拼边 + 掩码映射表
│   ├── decor.py          # 按坐标哈希撒装饰，破解平铺重复感
│   ├── props.py          # 顶视道具配方
│   ├── scene.py          # ASCII 地图 + 布局 → 场景清单
│   └── houses.py         # 参数化中世纪民居
├── reference/            # 深入文档
│   ├── pipeline.md       # 光、色带、辉光的每个参数
│   ├── recipes.md        # 造新怪物：形体、色带、五官
│   ├── scene.md          # 拼场景 / 关卡预览图
│   └── autotile.md       # 地形过渡块接 Godot / Tiled / Unity
├── templates/            # 可直接复制运行的骨架
│   ├── my_monsters.py    # 32px 怪物包
│   ├── my_boss.py        # 64px 大画布怪物包
│   ├── props_pack.py     # 建筑 / 植物 / 宠物 / 道具（7 件成品）
│   ├── chest_open.py     # 结构性动画：开宝箱（6 帧）
│   ├── doors_chests.py   # 两种转轴：侧视宝箱 + 木门
│   ├── map_example.txt   # ASCII 地图示例
│   └── map40.txt / .json # 40×25 湖 + 十字路示例与布局
└── examples/             # 成品示例图
```

---

## 加一只自己的怪物

不要改技能本体 —— 在工程里放一个 `my_monsters.py`，用 `--extra` 挂进来。契约只有两条：

1. designer 返回 `(img, mask, glow, glow_strength, glow_colour)`
2. 模块里定义 `register_monsters(bestiary)`，调用 `bestiary.register(name, designer, palettes, info)`

从 [`templates/my_monsters.py`](templates/my_monsters.py) 复制骨架，按 [`reference/recipes.md`](reference/recipes.md) 调形体与色带。

```bash
python forge/forge.py --extra ./my_monsters.py --out art --anims idle,walk
```

---

## 三条铁律（都是踩出来的）

1. **法线用半球高度场，不要用距离场本身。** 距离场在形体内部梯度为零 → 整块是平的，只剩满屏雪花噪点。
2. **环境光 `floor` 不能为 0。** 否则暗部一路压到纯黑，下半身糊成一块，形体全丢。
3. **抖动幅度必须极小。** 大面积抖动是喷枪噪点，不是像素画。

---

## 边界（本技能不做什么）

- **不做写实 / 厚涂 / 插画立绘 / 海报。** 需要那种质感请走扩散模型；反过来，AI 生图对 32×32 的像素网格控制力很差（糊边、色板失控），像素风不要用 AI 生图。
- **动画是形体无关的整块律动，不是关节动画。** 32px 画不出能读的四肢动作，`walk` 读的是起伏与节奏。要真正的迈步循环，得上骨骼（Spine / Godot `Skeleton2D`）。
- **场景是拼贴，不是场景生成器。** 能把精灵和手写地形 / 天光拼成一张关卡预览图，没有统一光照模型与遮挡关系。
- **加帧只买到平滑，买不到表现力。** 4 帧 → 8 帧更柔顺，但动作本身还是"整体上下弹"。

---

## 更多文档

| 想干什么 | 读哪个 |
|---|---|
| 完整用法、设计约定、踩坑记录 | [`SKILL.md`](SKILL.md) |
| 调光、调色带、调辉光 | [`reference/pipeline.md`](reference/pipeline.md) |
| 造新怪物 | [`reference/recipes.md`](reference/recipes.md) |
| 拼场景预览图 | [`reference/scene.md`](reference/scene.md) |
| 地形接引擎 | [`reference/autotile.md`](reference/autotile.md) |
| 版本变更 | [`CHANGELOG.md`](CHANGELOG.md) |

---

## 版本

当前最新条目见 [`CHANGELOG.md`](CHANGELOG.md)：v1.9 中世纪民居、v1.8 分层地图与顶视道具、v1.7 结构性动画真旋转、v1.6 逐帧动画注册、v1.5 多层地形与 ASCII 地图、v1.4 自动拼边、v1.3 无缝贴图。
