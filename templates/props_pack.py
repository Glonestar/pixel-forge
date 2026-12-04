"""props_pack.py — 建筑 / 植物 / 宠物 / 矿物 素材包（--extra 挂载）。

全部走同一条管线：剪影 → 分材质打光 → 手贴细节。尺寸不统一：
小件 32×32，高塔 32×48（打包会自动按最大格宽对齐，不会裁）。
"""
from __future__ import annotations

import numpy as np

import pixelforge as pf

OUTLINE = (14, 9, 20)


def _put(img, mask, sel, colour):
    img[sel & mask] = colour


def _taper(w, h, cx, y0, y1, half0, half1):
    m = np.zeros((h, w), dtype=bool)
    y0, y1 = int(round(y0)), int(round(y1))
    for y in range(y0, y1 + 1):
        t = (y - y0) / max(y1 - y0, 1)
        half = half0 + (half1 - half0) * t
        m |= pf.rect(w, h, cx - half, y, cx + half, y)
    return m


# ------------------------------------------------------------------ palettes

PLASTER = pf.ramp("#211d1a", "#332c26", "#4a423a", "#665b4f", "#877a6a", "#ada08c")
ROOF = pf.ramp("#2b1414", "#4d231d", "#733428", "#9c4a33", "#c46a44", "#e09268")
LEAF = pf.ramp("#101e0e", "#182d14", "#233f1a", "#325424", "#446d2e", "#5b8a3c", "#78a94e")
BARK = pf.ramp("#1a1208", "#2c1e0f", "#422d16", "#573b1e", "#6f4c28")
STONE = pf.ramp("#15161a", "#20242a", "#2d333b", "#3c444e", "#4f5864", "#646e7c")
# 岩石专用：比砌石亮两阶，否则 32px 小图上会糊成一团黑
ROCKC = pf.ramp("#2a2d33", "#3b4048", "#4e555f", "#646c78", "#7f8794", "#a0a8b4")
WOOD = pf.ramp("#140d06", "#2a1c0e", "#422c16", "#5c3e1f", "#79542b", "#96693a")
GEMC = pf.ramp("#08222b", "#0d3b47", "#145a66", "#22808c", "#3fb0b8", "#9fe8e2")
FUR = pf.ramp("#1d1512", "#33251f", "#4d372c", "#6b4d3b", "#8d6a51", "#b08b6a")
IRON = pf.ramp("#141821", "#2b3444", "#46536b", "#6d7d99", "#9aabc4", "#cfdcee")
WIN = (255, 208, 130)
WIN_DARK = (74, 62, 48)


# --------------------------------------------------------------------- house


def house():
    w = h = 32
    wall = pf.rect(w, h, 6, 14, 25, 27)
    roof = _taper(w, h, 16, 4, 14, 0.5, 11.5)     # 尖顶，不是平顶
    chimney = pf.rect(w, h, 20, 5, 22, 10)        # 要高出坡面才看得见，且单独用石色
    mask = wall | roof | chimney

    img, _ = pf.shade(wall, PLASTER, k=0.8, ao=0.2, roundness=0.4, floor=0.2)
    rimg, _ = pf.shade(roof, ROOF, k=1.0, ao=0.18, roundness=0.55, floor=0.18)
    img = np.where(roof[..., None], rimg, img)
    cimg, _ = pf.shade(chimney, STONE, k=0.6, ao=0.15, roundness=0.3, floor=0.22)
    img = np.where(chimney[..., None], cimg, img)

    # 檐下阴影 + 烟囱口（瓦缝不画横线：那会把三角屋顶切成宝塔）
    _put(img, mask, pf.rect(w, h, 6, 14, 25, 14) & mask, PLASTER[1])
    _put(img, mask, pf.rect(w, h, 20, 5, 22, 5) & chimney, STONE[0])
    _put(img, mask, pf.rect(w, h, 20, 6, 22, 6) & chimney, STONE[1])

    door = pf.rect(w, h, 14, 20, 18, 27) & wall
    _put(img, mask, door, WOOD[2])
    _put(img, mask, pf.rect(w, h, 15, 21, 17, 27) & door, WOOD[3])
    _put(img, mask, pf.ellipse(w, h, 17.4, 24.0, 0.6, 0.6) & door, (232, 200, 120))

    for wx in (9, 20):
        frame = pf.rect(w, h, wx - 0.6, 17, wx + 2.6, 20) & wall
        _put(img, mask, frame, WOOD[2])
        _put(img, mask, pf.rect(w, h, wx, 17.4, wx + 2, 19.6) & wall, WIN)

    glow = pf.union(pf.rect(w, h, 9, 17, 22, 20) & wall) & (img[..., 0] == WIN[0])
    return img, mask, glow, 0.35, (255, 190, 110)


# ---------------------------------------------------------------------- tree


def tree():
    w = h = 32
    trunk = _taper(w, h, 16, 18, 31, 1.5, 2.4)
    canopy = pf.blob(w, h, 16, 11.5, 9.5, 8.0, wob=0.10, freq=3.4, seed=2.2)
    canopy |= pf.blob(w, h, 10.5, 15.5, 5.4, 4.2, wob=0.12, freq=2.6, seed=5.1)
    canopy |= pf.blob(w, h, 21.5, 15.0, 5.6, 4.4, wob=0.12, freq=2.9, seed=8.3)
    canopy = pf.despeckle(canopy, 2)
    mask = trunk | canopy

    img, _ = pf.shade(canopy, LEAF, k=1.1, ao=0.22, roundness=1.35, floor=0.2)
    timg, _ = pf.shade(trunk, BARK, k=0.8, ao=0.2, roundness=0.5, floor=0.22)
    img = np.where(trunk[..., None], timg, img)

    # 叶簇：暗块压底、亮块点顶，避免整团平涂
    for cx, cy, r in ((9.0, 9.0, 3.2), (17.5, 8.0, 3.6), (23.0, 12.5, 2.8)):
        _put(img, mask, pf.ellipse(w, h, cx, cy, r, r * 0.8) & canopy, LEAF[5])
    for cx, cy, r in ((7.0, 16.0, 2.6), (16.0, 18.5, 3.0), (24.0, 19.0, 2.4)):
        _put(img, mask, pf.ellipse(w, h, cx, cy, r, r * 0.7) & canopy, LEAF[1])
    _put(img, mask, pf.rect(w, h, 15, 20, 15, 27) & trunk, BARK[4])
    return img, mask, None, 0.0, (255, 255, 255)


# --------------------------------------------------------------------- tower


def tower():
    w, h = 32, 48
    body = pf.rect(w, h, 9, 12, 22, 46)
    crown = pf.rect(w, h, 8, 8, 23, 12)
    for x in range(8, 24, 4):                      # 城垛
        crown = pf.minus(crown, pf.rect(w, h, x, 8, x + 1, 10))
    mask = body | crown

    img, _ = pf.shade(mask, STONE, k=0.75, ao=0.18, tex=0.02, seed=3.0,
                      roundness=0.35, floor=0.2)
    _put(img, mask, pf.rect(w, h, 8, 12, 23, 12) & mask, STONE[1])   # 檐口
    _put(img, mask, pf.rect(w, h, 9, 46, 22, 46) & mask, STONE[1])   # 地基

    for row, y in enumerate(range(16, 45, 6)):
        for col, x in enumerate((11, 14, 18, 21)):
            lit = (row * 4 + col) % 3 != 1
            win = pf.rect(w, h, x - 0.5, y, x + 1.5, y + 2.5) & mask
            _put(img, mask, win, WIN if lit else WIN_DARK)
    door = pf.rect(w, h, 14, 40, 18, 46) & mask
    _put(img, mask, door, WOOD[2])
    return img, mask, pf.rect(w, h, 10, 15, 23, 45) & mask, 0.3, (255, 190, 110)


# ---------------------------------------------------------------------- rock


def rock():
    """岩石：距离场打光对"多平面物体"是失效的，连出两版都是一团灰云。

    改成像素画的传统做法——先定剪影，再用几条硬对角线切出三个平面，
    每个平面填一个平色。石头是靠"面"读出来的，不是靠渐变。
    """
    w = h = 32
    mound = pf.rect(w, h, 6, 15, 25, 26)
    mound |= pf.ellipse(w, h, 16, 15, 10.0, 6.0)
    for cx, cy in ((6, 26), (25, 26)):
        mound = pf.minus(mound, pf.ellipse(w, h, cx, cy, 3.0, 2.6))
    mask = pf.despeckle(mound, 2)

    yy, xx = pf.grid(h, w)
    diag = xx + yy * 1.25                     # 左上方向的"深度"坐标
    img = np.zeros((h, w, 3), dtype=np.uint8)
    img[mask] = ROCKC[2]                      # 正面
    img[mask & (diag < 30)] = ROCKC[4]        # 顶面
    img[mask & (diag < 24)] = ROCKC[5]        # 顶面高光棱
    img[mask & (diag > 41)] = ROCKC[1]        # 右下阴影面
    img[mask & (diag > 47)] = ROCKC[1]

    # 棱线：两条实心折线，把三个面分开
    for a, b in (((6, 15), (16, 10)), ((16, 10), (26, 15))):
        _put(img, mask, pf.line((h, w), a[0], a[1], b[0], b[1], 1.0), ROCKC[3])
    for a, b in (((8, 21), (15, 19)), ((15, 19), (23, 21))):
        _put(img, mask, pf.line((h, w), a[0], a[1], b[0], b[1], 1.0), ROCKC[1])
    # 一道裂纹
    for a, b in (((18, 20), (17, 24)),):
        _put(img, mask, pf.line((h, w), a[0], a[1], b[0], b[1], 1.0), ROCKC[0])
    return img, mask, None, 0.0, (255, 255, 255)


# ----------------------------------------------------------------------- gem


def gem():
    w = h = 32
    top = _taper(w, h, 16, 6, 13, 1.5, 7.5)
    mid = pf.rect(w, h, 9, 13, 23, 14)
    bot = _taper(w, h, 16, 15, 25, 7.0, 2.0)
    mask = top | mid | bot

    img, _ = pf.shade(mask, GEMC, light=(-0.5, -0.8, 0.5), k=1.3, ao=0.12,
                      roundness=0.9, floor=0.26)
    # 切面：左上亮、右下暗、中间一道高光
    _put(img, mask, pf.line((h, w), 16, 6, 9, 13, 1.2) & mask, GEMC[4])
    _put(img, mask, pf.line((h, w), 16, 6, 23, 13, 1.2) & mask, GEMC[2])
    _put(img, mask, pf.line((h, w), 9, 13, 16, 25, 1.2) & mask, GEMC[3])
    _put(img, mask, pf.line((h, w), 23, 13, 16, 25, 1.2) & mask, GEMC[1])
    _put(img, mask, pf.rect(w, h, 16, 13, 16, 22) & mask, GEMC[5])
    _put(img, mask, pf.rect(w, h, 14, 10, 15, 12) & mask, (230, 255, 250))
    return img, mask, mask, 0.55, (120, 230, 225)


# ----------------------------------------------------------------------- cat


def cat():
    w = h = 32
    body = pf.blob(w, h, 16, 23.0, 8.0, 6.6, wob=0.03, freq=2.0, seed=1.4,
                   squash_bottom=1.05)
    head = pf.blob(w, h, 16, 13.5, 6.2, 5.4, wob=0.04, freq=2.4, seed=3.7)
    ear_l = _taper(w, h, 11.5, 6.0, 11.0, 0.8, 2.6)
    ear_r = _taper(w, h, 20.5, 6.0, 11.0, 0.8, 2.6)
    mask = body | head | ear_l | ear_r

    img, _ = pf.shade(mask, FUR, k=0.95, ao=0.2, roundness=1.1, floor=0.2)
    # 肚皮与口鼻提亮
    _put(img, mask, pf.ellipse(w, h, 16, 26.5, 4.6, 2.6) & mask, FUR[5])
    _put(img, mask, pf.ellipse(w, h, 16, 16.2, 2.6, 1.8) & mask, FUR[5])
    for ex in (13.4, 18.6):
        _put(img, mask, pf.ellipse(w, h, ex, 13.2, 1.5, 1.8) & mask, (18, 14, 16))
        _put(img, mask, pf.rect(w, h, ex - 0.6, 12.2, ex - 0.1, 13.0), (240, 250, 218))
    _put(img, mask, pf.rect(w, h, 15.2, 16.0, 16.2, 16.8) & mask, (206, 120, 126))
    # 尾巴
    tail = pf.line((h, w), 23.5, 27.0, 28.0, 24.0, 2.4)
    tail = pf.line((h, w), 28.0, 24.0, 29.0, 19.0, 2.0) | tail
    mask |= tail
    timg, _ = pf.shade(tail, FUR, k=0.8, ao=0.1, roundness=1.0, floor=0.24)
    img[tail] = timg[tail]
    return img, mask, None, 0.0, (255, 255, 255)


# -------------------------------------------------------------------- barrel


def barrel():
    """木桶：上一版是个直上直下的方块。桶必须"鼓"——逐行算半径。"""
    w = h = 32
    body = np.zeros((h, w), dtype=bool)
    for y in range(10, 28):
        t = (y - 10) / 17.0
        half = 5.2 + 2.2 * np.sin(np.pi * t)      # 中间鼓、两头收
        body |= pf.rect(w, h, 16 - half, y, 16 + half, y)
    mask = pf.despeckle(body, 2)

    img, _ = pf.shade(mask, WOOD, k=0.9, ao=0.2, roundness=1.0, floor=0.2)
    # 桶板竖缝：跟着鼓形走
    for x in (11.0, 14.0, 18.0, 21.0):
        _put(img, mask, pf.rect(w, h, x, 11, x, 26) & mask, WOOD[1])
    # 铁箍：两条，位置在鼓起来的上下
    for y in (12, 25):
        t = (y - 10) / 17.0
        half = 5.2 + 2.2 * np.sin(np.pi * t)
        band = pf.rect(w, h, 16 - half, y, 16 + half, y + 1) & mask
        _put(img, mask, band, IRON[3])
        _put(img, mask, pf.rect(w, h, 16 - half, y, 16 + half, y) & mask, IRON[4])
    # 顶面与桶底
    _put(img, mask, pf.ellipse(w, h, 16, 10.6, 5.4, 1.5) & mask, WOOD[3])
    _put(img, mask, pf.ellipse(w, h, 16, 10.2, 3.4, 0.9) & mask, WOOD[4])
    _put(img, mask, pf.ellipse(w, h, 16, 27.0, 5.0, 1.2) & mask, WOOD[0])
    return img, mask, None, 0.0, (255, 255, 255)


PACK = [
    ("house", house, (PLASTER, ROOF), "小屋", "House", "灰泥墙 + 陶瓦顶", "窗内暖光"),
    ("tree", tree, (LEAF, BARK), "大树", "Tree", "树冠 + 树干", "叶簇明暗分层"),
    ("tower", tower, (STONE, WOOD), "石塔", "Stone Tower", "砌石塔身", "窗格灯火"),
    ("rock", rock, (STONE,), "岩石", "Rock", "粗凿岩块", "裂纹 + 高光"),
    ("gem", gem, (GEMC,), "宝石", "Gem", "切面晶体", "内部自发光"),
    ("cat", cat, (FUR,), "猫", "Cat", "毛皮", "竖瞳 + 尾巴"),
    ("barrel", barrel, (WOOD, IRON), "木桶", "Barrel", "木条 + 铁箍", "顶面收缩"),
]


def register_monsters(bestiary) -> None:
    for name, fn, palettes, zh, en, material, traits in PACK:
        bestiary.register(
            name, fn, palettes=palettes,
            info={"zh": zh, "en": en, "material": material,
                  "light": "左上 45°", "traits": traits},
        )

