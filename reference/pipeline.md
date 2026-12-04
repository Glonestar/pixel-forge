# 渲染管线参考

## 数据流

```
designer()
  ├─ 形体   blob / ellipse / rect / line / union / minus      → mask (h,w) bool
  ├─ 打光   shade(mask, ramp, ...)                            → img (h,w,3) uint8
  ├─ 细节   stamp() / 直接 img[mask] = colour                  → 覆盖 img
  └─ 返回   (img, mask, glow_mask, glow_strength, glow_colour)
        ↓
     finish(img, mask, scale, outline, glow...)  → PIL.Image（描边、放大、辉光）
     squash(img, mask, sy, sx, glow)             → 第 2 帧
```

## 形体原语

| 函数 | 签名 | 用途 |
|---|---|---|
| `ellipse` | `(w, h, cx, cy, rx, ry)` | 硬边椭圆，眼睛/高光/斑点 |
| `blob` | `(w, h, cx, cy, rx, ry, wob, freq, seed, squash_bottom)` | 有机边缘，胶质/幽魂/兜帽 |
| `rect` | `(w, h, x0, y0, x1, y1)` | 石块、躯干、嘴缝（**含端点**） |
| `line` | `(shape, x0, y0, x1, y1, t)` | 裂隙、触须，`t` 是线宽 |
| `union` | `(*masks)` | 并集 |
| `minus` | `(a, b)` | 差集，用来挖洞/削角 |

`blob` 的两个关键参数：`wob`（边缘起伏量，0.04~0.1）、`squash_bottom`
（>1 压扁下半，史莱姆/魔像脚用 1.2~1.5）。

## shade()：打光与量化

```python
img, inten = pf.shade(mask, cols, light=(-0.5, -0.8, 0.5), k=1.0, gamma=1.0,
                      ao=0.2, tex=0.0, dither=0.0, seed=0.0,
                      roundness=1.0, floor=0.0)
```

| 参数 | 作用 | 经验值 |
|---|---|---|
| `cols` | 色带，**暗 → 亮**，长度 = 阶数 | 5~7 阶最佳，6 阶最稳 |
| `light` | 主光方向（指向光源） | 全目录统一 `(-0.5, -0.8, 0.5)` 左上 |
| `k` | 斜率放大，越大越「球」 | 石头 0.8 · 胶质 1.0 · 高光强 1.2 |
| `gamma` | `<1` 提亮暗部，`>1` 压暗 | 0.9~1.2 |
| `ao` | 边缘自阴影（环境光遮蔽） | 0.14~0.26 |
| `tex` | 表面噪点（只给岩石） | 0~0.05，超过就是脏 |
| `roundness` | `>1` 更圆润黏稠，`<1` 更硬朗 | 胶质 1.5 · 幽灵 1.3 · 石头 0.7 |
| `floor` | **环境光底噪**，见铁律 2 | 0.14~0.24 |
| `dither` | 色带交界抖动 | 0~0.3，见铁律 3 |
| `steps` | 强制量化阶数，覆盖自动级联 | 不传即自动 |
| `auto_steps` | 是否按画布尺寸自动加阶 | 默认 `True` |

内部顺序：距离场 → 半球高度场 → 梯度求法线 → 主光点积 → AO → gamma →
floor → 按阈值量化到色带。

## 色阶级联

```python
pf.ramp_steps_for((64, 64))        # -> 8
pf.expand_ramp(cols, 8)            # 把 6 阶色带插值成 8 阶
```

`shade()` 在 `auto_steps=True` 时先按 `max(h, w)` 决定阶数（<40px 保持 6 阶，
之后 64→8、96→10、128→12、256→16），再把作者给的色带插值展开。

- **为什么要级联**：高度场是连续的，阶数固定时每一条量化边界就是一个可见的环。
  128px 的球用 6 阶是一块块台阶，12 阶才读得出球。
- **它买不到什么**：五官大小、比例、结构。64px 的怪升到 8 阶只是"柔和一点"，
  眼睛太大、嘴像舌头这些毛病得改形体，不是加阶。
- 细节代码里引用的 `COLS[4]` 之类仍然有效——展开只发生在 `shade()` 内部，不改你的
  色带变量。

## 无缝地形

地形不走 `shade()`，走 `tiles.py`。原因写在 `SKILL.md` 里：距离场从 mask 边界往里
长、`_box3()` 用边缘 padding，两者都不可能平铺。`tiles.py` 用格点噪声取模环绕 +
`np.roll` 梯度 + 逐像素量化，构造上无缝。

```python
import tiles as tl
img = tl.material("grass", size=64)      # (64,64,3) uint8
tl.seam_ratio(img)                        # ≈1 即无缝
tl.tile_preview(img, 3).save("x.png")     # 3x3 目测
```

## finish()：描边、放大、辉光

```python
pf.finish(img, mask, scale=10, outline=(14, 9, 20),
          glow=glow_mask, glow_colour=(255, 140, 40),
          glow_strength=0.6, glow_radius=scale * 0.32)
```

- `outline` 是**剪影外扩 1px** 的描边，用来把怪物从暗背景里剖出来。换背景时先调这个。
- `glow_radius` 上限约 `scale * 0.32`；再大就糊成一团光雾，看不出形状。
- `glow_strength` 0.3（微弱内发光）~ 0.9（岩浆/鬼火级）。

## squash()：第 2 帧

```python
im2, mk2, gl2 = pf.squash(img, mask, sy=0.92, sx=1.04, glow=glow)
```

最近邻重采样 + 底部居中锚定。`sy` 0.90~0.94、`sx` 1.02~1.06 是「呼吸」；
再大就变成蹦跳，需要 3~4 帧。

## squash() / transform()：动画帧

```python
im2, mk2, gl2 = pf.transform(img, mask, glow, sy=0.92, sx=1.04, dy=-2, dx=0)
```

最近邻重采样 + 底部中心锚定，`dy` 负值向上。`squash()` 是 `sy/sx` 的兼容别名。

| 参数 | 作用 | 经验值 |
|---|---|---|
| `sy` | 纵向压缩 | 呼吸 0.94~0.97，受击 0.90，蓄力 1.08 |
| `sx` | 横向拉伸 | 与 `sy` 反向配，总和别超 8% |
| `dy` | 上移（负）/ 下移（正） | 走路 2px，浮空 2px，1px 是下限 |

**幅度下限**：位移 < 1px 或压扁 < 5% 时，肉眼读不出在动，等于白做。

### 结构性动画：`register_frames`

整块变换改变不了剪影。开盖/开门这类要形状变，走逐帧：

```python
def chest_frame(i):                       # i = 0 .. count-1
    img, mask, glow, gs, gcol = ...       # 每帧自己算
    return img, mask, glow, gs, gcol

bestiary.register_frames("chest", chest_frame, anim="open", count=6, ms=90)
```

- 只覆盖同名动画；其它动画仍走 `ANIMS`（宝箱照样有 idle）。
- `--anims all` 自动带上；`sheet.json` 里带帧矩形和 `ms`。
- 每帧可以带**自己的** `glow_strength` / `glow_colour`，所以"越开越亮"是逐帧给的，
  不需要全局参数。

**转轴的正确表达**：先看轴的方向。

| 轴 | 手法 | 参数 |
|---|---|---|
| 水平（箱盖、书、井盖） | 旋转：端点绕铰链扫弧 | `pf.line(hx,hy, hx+L·cosθ, hy−L·sinθ, t=厚度)`，θ 从 0° 到 ~64° |
| 竖直（门、窗、柜门） | 水平压缩：锚定铰链侧 | 宽度 `W·(1−0.88t)`，竖纹与把手跟着自由边 |

整块 `dy` 上移是错的——那读成"物体在跳"，不是"盖子转开"。用错轴同理。

**闭合帧必须严格覆盖**：`腔 & ~盖` 若差 1px 非空，光晕会从缝里漏出来。几何上按"半厚 ≥
腔顶到轴的距离"检查，并且闭合帧显式把 glow 清零。

## despeckle()：清理毛边

```python
mask = pf.despeckle(mask, min_neighbors=2)
```

删掉正交邻居少于 `min_neighbors` 的像素。用于 `squash_bottom` 压平后留下的孤岛、
`wob` 过大产生的 1px 突出。

**顺序很重要**：必须在 `_dissolve()` 这类「故意造碎边」的操作**之前**调用，
否则会把有意的须状下摆一起吃掉。

## add_glow_halo()：1× 资产的真辉光

```python
rgba = pf.add_glow_halo(rgba, glow_mask, colour, strength=0.7, radius=2)
```

`finish()` 的 bloom 只改 RGB，alpha 仍是二值 → 1× 资产在引擎里没有辉光。这个函数
在描边外侧（不覆盖描边）用 4×4 Bayer 抖动写**实心**发光像素，只在发光源 3px 内，
所以不会整圈剪影发光。输入输出都是 `(h,w,4)` uint8 数组。

## recolour()：色带换色

```python
img = pf.recolour(img, {old_rgb: new_rgb, ...})
```

精确匹配换色。精灵已被量化到色带，所以一次就能换掉整个材质，而手绘强调色
（宝石、白高光）默认不受影响。`forge.py --variants` 的表由 HSL 自动生成。

## 症状速查

| 症状 | 病因 | 修法 |
|---|---|---|
| 整块发平，只有边缘有明暗 | 拿距离场直接当法线 | 用 `shade()` 默认的半球高度场，别自己拿 `chamfer()` 造法线 |
| 下半身糊成黑块 | `floor=0` | 给 0.14~0.24；岩石调高，幽魂调低 |
| 满屏雪花、喷枪感 | `dither` 或 `tex` 太大 | `dither→0`，`tex≤0.05` |
| 高光像贴纸 | 高光椭圆太大、边缘硬 | 缩到 1~2px，一只怪物只留一处 |
| 眼睛像「勾」或眉毛 | 高光块盖住了眼睛上半 | 高光改成 1×2 竖条，放在瞳孔左上角**内侧** |
| 嘴完全看不见 | 嘴落在暗部且颜色接近 | 改用高对比色（暗红 56,21,27 / 亮粉），或加一圈亮边 |
| 裂隙像虚线 | 用噪声随机删了线像素 | 画实心 1px，只用色阶变化表现温度 |
| 石头像机器人 | 全是矩形堆叠 | 混入 `blob`，或对四角做 1~2px 削角 |
| 发光糊成一片 | `glow_radius` / `strength` 过大 | radius ≤ `scale*0.32`，strength ≤ 0.7 |
| 放大后边缘发虚 | 用了线性插值 | 只用 `Image.NEAREST` / `image-rendering: pixelated` |
| 王冠/帽子与身体之间一道黑缝 | 分件没重叠，且底部取了色带最暗一阶 | 上件下探 1~2px 与身体重叠；底阶用 `ramp[1]` 不用 `ramp[0]`；再在身体上加接触阴影 |
| 脸糊成一团，读不出五官 | 裂缝/纹理穿过五官区，或眉+眼+嘴挤在 2~3 行里 | 纹理裁到五官区之外；32px 只留「眉+眼」或「眼+嘴」，别三者都塞 |
| 精灵下方有孤立的 1px 散点 | `blob(squash_bottom=...)` 压平后 `wob` 留下孤岛 | `pf.despeckle(mask, 2)`，且必须在 `_dissolve()` 之前 |
| 剪影边缘多一根 1px「天线」 | `blob` 的 `wob` 过大 | 降 `wob`；非故意处用 `despeckle` 清掉 |
| 1× 资产进引擎后没有辉光 | `finish()` 的 bloom 只改 RGB，alpha 仍二值 | 用 `pf.add_glow_halo()` 写实心抖动像素 |
| 看不出动画在动 | 位移 < 1px 或压扁 < 5% | 走路给 2px + 8% 压扁；1px 是下限不是目标 |
| 多平面物体（岩石、箱子、建筑）糊成一团 | 拿距离场打光当万能解 | 距离场只适合"单一体积"的形体。多平面物体要手贴硬边色块：用几条对角线把剪影切成 2~4 个面，每个面填一个平色，**不要渐变** |
| 三角屋顶被切成宝塔 | 在斜面上画了水平瓦缝 | 32px 的斜面上一画横线就断成层。要么不画，要么沿坡向画 |
