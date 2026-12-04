# 场景合成配方（拼贴，不是生成）

> 本文末尾的「分层地图管线」是 v1.8 新增的另一条路：不再把一整张图画死在 numpy 里，
> 而是生成一份 pixelbolt 场景清单（11 层 tilemap + 摆放），由引擎合成。想要**可编辑的地图**
> 走那一条；想要一张**宣传图/预览图**走上面的手写合成。

这是一份**可运行的合成配方**，用来把已经渲染好的精灵摆进一张更大的画面：关卡预览图、
宣传截图、图鉴封面。

**它不是场景生成器。** 天空和地形是手写的色阶与剪影，精灵各自带着 32px 时的打光和
饱和度过来了，和背景没有统一的光照模型，也没有遮挡、投影角度、贴图平铺这些场景化
需要的东西。把它当成"排版工具"，不要当成"美术工具"。

已实测尺寸：256×144（16:9 的 16-bit 分辨率）。更大也能跑，但背景的粗糙会一起放大。

## 完整代码

复制到工程里，改 `scene()` 的参数与 `cast` 列表即可。

```python
from pathlib import Path
import numpy as np
from PIL import Image
import pixelforge as pf


def scene(width=256, height=144, sprite_dir="pixel-art-out/monsters", cast=None):
    sky = pf.ramp("#1a1430", "#2a2048", "#40325f", "#5b4a78", "#7d689a")
    hill_far = pf.ramp("#161226", "#1d1833")
    grass = pf.ramp("#12200f", "#1a2c14", "#24391a", "#2f4720")
    dirt = pf.ramp("#241a12", "#31241a", "#40301f")

    px = np.zeros((height, width, 3), dtype=np.uint8)
    yy, xx = pf.grid(height, width)
    horizon = int(height * 0.62)

    # 1. 天空：色带 + 交界处 4x4 Bayer 抖动，避免硬阶
    band = np.clip((yy / horizon) * len(sky), 0, len(sky) - 1).astype(int)
    thr = pf.BAYER[yy % 4, xx % 4]
    frac = (yy / horizon) * len(sky) - band
    band = np.clip(band + ((frac > 0.5 + (thr - 0.5) * 0.5)).astype(int), 0, len(sky) - 1)
    px[:horizon] = np.array(sky, dtype=np.uint8)[band][:horizon]

    # 2. 远山：每列一个高度，逐列竖填。注意是 ridge[x]，不是整列取 min
    xs = np.arange(width)
    for layer, (amp, base, colour) in enumerate(
        ((7.0, horizon - 12, hill_far[0]), (4.0, horizon - 6, hill_far[1]))
    ):
        ridge = (base - amp * (0.5 + 0.5 * np.sin(xs / (17 + layer * 9) + layer * 2.1))).astype(int)
        for x in range(width):
            px[max(ridge[x], 0):horizon, x] = colour

    # 3. 地面：草皮 4px + 泥土，交界按 x 打散，避免一条直线
    for x in range(width):
        top = horizon + int(1.5 * np.sin(x / 9.0))
        px[top:top + 4, x] = grass[2]
        px[top + 1:top + 3, x] = grass[3] if (x + top) % 3 else grass[1]
        px[top + 4:, x] = dirt[1]
        if (x + top) % 7 < 2:
            px[top + 4, x] = dirt[0]

    canvas = Image.fromarray(px, "RGB")   # 别忘了这一步：转回 PIL 再贴精灵

    # 4. 精灵 + 落地投影
    for name, sx, sy in (cast or []):
        p = Path(sprite_dir) / name / "idle_0.png"
        if not p.exists():
            continue
        sp = Image.open(p).convert("RGBA")
        shadow = np.zeros((8, 26, 4), dtype=np.uint8)
        shadow[pf.ellipse(26, 8, 13, 4, 12, 3), 3] = 110
        sh = Image.fromarray(shadow, "RGBA")
        canvas.paste(sh, (sx + 4, sy + sp.height - 6), sh)
        canvas.paste(sp, (sx, sy), sp)

    # 5. 暗角：让视线聚到中间，顺便掩掉背景的平
    arr = np.asarray(canvas).astype(np.float32)
    vx = np.clip((xx - width / 2) / (width / 2), -1, 1)
    vy = np.clip((yy - height / 2) / (height / 2), -1, 1)
    vig = np.clip(1.0 - 0.42 * (vx ** 2 + vy ** 2) ** 1.1, 0.45, 1.0)[..., None]
    return Image.fromarray(np.clip(arr * vig, 0, 255).astype(np.uint8), "RGB")
```

## 三个坑（都踩过）

1. **山脊高度必须逐列算。** 写成 `ridge[:, x].min()` 会把整片天空涂成山色——症状是
   整张图几乎全黑，只剩精灵。
2. **写完 numpy 画布要转回 PIL 再贴精灵。** 忘了这步，`np.asarray(canvas)` 拿到的是
   空底图，最终只剩精灵和纯色背景。
3. **暗角下限别低于 0.45。** 低于这个值暗部会糊成死黑，和"floor 不能为 0"是同一条
   道理。

## 想要更像"场景"该补什么

- **统一光向**：给每只精灵按其在场景中的位置做一次整体明度/色偏，而不是各自用
  32px 时的光照。
- **遮挡**：按 y 排序绘制，前景元素盖住后景。
- **贴图平铺**：地面现在可以用 `forge.py --tiles` 生成的无缝材质（`forge/tiles.py`），
  替换下面这段纯色带；接缝由 `tile_noise()` 的取模环绕保证，`seam_ratio` ≈1。
- **空气透视**：越远的层整体向雾色插值、降低对比度。

---

# 分层地图管线（v1.8）

`forge/scene.py` 把一张 ASCII 地图 + 一份布局 JSON 变成 pixelbolt 的场景清单。
和上面的 numpy 合成是两条路：这条产出**可编辑的地图**（11 层 tilemap），不是一张死图。

```powershell
& "<python>" "<skill>/forge/forge.py" --props --out art
& "<python>" "<skill>/forge/forge.py" --scene-map map.txt --scene-layout map.layout.json --out art
```

没有 `--scene-layout` 时会自动找同名的 `map.layout.json`；都没有就只出地形。

## 地图字符

| 字符 | 含义 |
| --- | --- |
| `g` | 草 |
| `s` | 沙 |
| `w` | 水 |
| `t` | 石板路（渲染时从底层搬走，单独成 `road` 层） |
| `d` | 土（并入草，底层只有三材质） |

## 布局 JSON

```json
{
  "name": "hamlet",
  "shelf": 2,
  "forest": [[32, 4, 7.5, 6.5], [29, 7, 5, 4]],
  "yard": [[23, 11, 6.4, 5.0]],
  "corridors": [{ "x1": 17, "y1": 11, "x2": 22, "y2": 14 }],
  "props": [{ "asset": "inn", "col": 22.5, "row": 12, "name": "inn" }],
  "lighting": { "ambient": 0.84, "scope": "all",
                "lights": [{ "sun": [0.55, 0.85], "color": "#ffd9a0", "strength": 0.55 }] }
}
```

- `forest` / `yard`：椭圆列表 `[cx, cy, rx, ry]`，边界按 `(x,y)` 哈希抖动，只保留最大连通块，
  落在非草格上的自动丢弃——所以形状不会是一块矩形。
- `props`：`col` / `row` 可以是小数（半格），象限按"脚底"锚定，自动写 `anchor: [0, 高度]`，
  不给脚底锚点 pixelbolt 会警告"投不出影子"。
- `corridors`：给场院补一条连到路口的矩形。

## 掩码怎么来的

| 掩码 | 算法 |
| --- | --- |
| `road` | 字符为 `t` 的格 |
| `deep` | 所有 `w` 格 |
| `shallow` | 到最近非水格的 BFS 距离 ≤ `shelf` |
| `shore-foam` | 紧邻 `s` 的水格 |
| `tree-shade` | 到林地距离 ≤3 且哈希 > 0.45 的草格 |
| `scatter-*` | 草（去掉林地/场院）/ 水 / 泡沫 / 路面 |

## 场景清单里的素材从哪来

autotile 集是 `pixel_compile` 编出来的，存在 pixelbolt 的 store 里，只能按 **revision**
引用。所以 `scene.py` 里有一张 `DEFAULT_TILESETS` 表；重新编译后要把新 revision 填进去，
或者用 `--scene-tilesets manifest.json` 传一份覆盖。

道具则按路径引用（`props/*.json`），不占 revision，改了立刻生效。

## 导出到引擎时的真相

`pixelbolt scene --out` 出一包：`scene.png`、`planes/`、`scene.tmx`、`scene.tscn`、`tileset.tres`。

- **`.tmx` 是完整的**：11 层、每层块数都对，Tiled 打开就能改。
- **`.tscn` 不是地图**：只有背景 + 一张扁平预览图，没有 `TileMapLayer`。想在 Godot 里
  编辑，要么导入 tmx，要么自建 TileMapLayer 把 `tileset.tres` 挂上。

