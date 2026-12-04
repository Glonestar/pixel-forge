"""doors_chests.py — 两种转轴的结构动画。

上一版宝箱用"顶边锚定压缩"表达开盖，读感是**平移抬升**，不是翻转。
这里换成真正的旋转：盖子是一条厚线，端点绕铰链扫过一段弧，逐帧画不同角度。
像素上会自然出现阶梯，那正是像素动画该有的样子。

对照着做一扇门：门的轴是竖的，所以用**水平压缩**（锚定在铰链侧），
不是旋转——正视角度下门叶往里转，投影宽度变小。
"""
from __future__ import annotations

import math

import numpy as np

import pixelforge as pf

WOOD = pf.ramp("#140d06", "#2a1c0e", "#422c16", "#5c3e1f", "#79542b", "#96693a")
IRON = pf.ramp("#141821", "#2b3444", "#46536b", "#6d7d99", "#9aabc4", "#cfdcee")
GOLD = pf.ramp("#3a2606", "#6b4810", "#9c6c1c", "#c8912f", "#e8bb55", "#ffe89a")
PLASTER = pf.ramp("#211d1a", "#332c26", "#4a423a", "#665b4f", "#877a6a", "#ada08c")
ROOM = (14, 10, 8)


def _put(img, mask, sel, colour):
    img[sel & mask] = colour


# --------------------------------------------------------------- chest (side)


CS_W = CS_H = 32
CS_HINGE = (7.0, 17.0)
CS_LEN = 16.5          # 必须够长，闭合时盖住整条内腔（否则右侧漏金）
# 半厚必须 ≥ 腔顶到盖中线的距离（2.0px），否则闭合帧会在腔顶漏出一排光晕像素
CS_THICK = 4.4


def _cs_base():
    box = pf.rect(CS_W, CS_H, 6, 18, 27, 29)
    box = pf.despeckle(box, 2)
    img, _ = pf.shade(box, WOOD, k=0.8, ao=0.2, roundness=0.3, floor=0.2)

    # 内腔必须被闭合的盖子完全盖住，否则关闭帧会漏出一条金缝
    cavity = pf.rect(CS_W, CS_H, 8, 15, 23, 18)
    _put(img, box | cavity, cavity, (30, 18, 10))
    for cx, r in ((11.0, 1.8), (15.0, 2.0), (19.0, 1.7), (22.0, 1.4)):
        coin = pf.ellipse(CS_W, CS_H, cx, 16.8, r, r * 0.55) & cavity
        _put(img, box | cavity, coin, GOLD[2])
        _put(img, box | cavity, pf.ellipse(CS_W, CS_H, cx - 0.5, 16.4, r * 0.5, r * 0.24) & cavity, GOLD[4])

    for bx in (10.0, 23.0):
        _put(img, box, pf.rect(CS_W, CS_H, bx, 18, bx + 1, 29), IRON[3])
        _put(img, box, pf.rect(CS_W, CS_H, bx, 18, bx, 29), IRON[4])
    _put(img, box, pf.rect(CS_W, CS_H, 6, 18, 27, 19) & box, WOOD[1])
    # 锁扣落在箱体前沿
    _put(img, box, pf.rect(CS_W, CS_H, 15, 17, 17, 21) & (box | cavity), IRON[3])
    return img, box | cavity


_CS_BASE = _cs_base()


def chest_side_frame(i: int, n: int = 6):
    t = i / (n - 1)
    ang = math.radians(0 + 64 * t)                  # 从平放扫到 64°
    hx, hy = CS_HINGE
    ex = hx + CS_LEN * math.cos(ang)
    ey = hy - CS_LEN * math.sin(ang)

    lid = pf.line((CS_H, CS_W), hx, hy, ex, ey, CS_THICK)
    base_img, base_mask = _CS_BASE
    limg, _ = pf.shade(lid, WOOD, k=0.9, ao=0.18, roundness=0.9, floor=0.22)
    # 铁箍：沿盖子长度在 1/4 与 3/4 处各一道
    for f in (0.28, 0.72):
        bx, by = hx + (ex - hx) * f, hy + (ey - hy) * f
        _put(limg, lid, pf.ellipse(CS_W, CS_H, bx, by, 1.2, 1.6) & lid, IRON[3])

    img = base_img.copy()
    img[lid] = limg[lid]
    mask = base_mask | lid

    open_amt = max(0.0, (t - 0.15) / 0.85)
    glow = pf.rect(CS_W, CS_H, 8, 15, 23, 18) & base_mask & ~lid
    if i == 0:
        glow = np.zeros_like(glow)          # 闭合时不该有光
    return img, mask, glow, round(0.10 + 0.45 * open_amt, 2), (255, 196, 110)


def chest_side():
    img, mask, _g, _s, _c = chest_side_frame(0)
    return img, mask, None, 0.0, (255, 196, 110)


# --------------------------------------------------------------------- door

D_W, D_H = 32, 48
D_HINGE_X = 9.0
D_TOP, D_BOT = 8, 42
D_LEAF_W = 14.0


def door_frame(i: int, n: int = 6):
    t = i / (n - 1)
    frame = pf.rect(D_W, D_H, 6, 6, 26, 44)
    frame = pf.minus(frame, pf.rect(D_W, D_H, 8, D_TOP, 24, D_BOT))
    fimg, _ = pf.shade(frame, PLASTER, k=0.7, ao=0.22, roundness=0.3, floor=0.2)

    img = np.zeros((D_H, D_W, 3), dtype=np.uint8)
    img[frame] = fimg[frame]
    mask = frame.copy()

    # 门里的黑：门一开就露出来（底部给一条淡地面，免得纯黑一片）
    room = pf.rect(D_W, D_H, 8, D_TOP, 24, D_BOT)
    _put(img, mask | room, room, ROOM)
    _put(img, mask | room, pf.rect(D_W, D_H, 8, D_BOT - 3, 24, D_BOT) & room, (26, 20, 16))
    _put(img, mask | room, pf.rect(D_W, D_H, 8, D_BOT - 3, 24, D_BOT - 3) & room, (34, 26, 20))

    # 门叶：锚定在铰链侧，宽度随开合收缩（正视角度下的"往里转"）
    w = max(2.0, D_LEAF_W * (1.0 - 0.88 * t))
    leaf = pf.rect(D_W, D_H, D_HINGE_X, D_TOP, D_HINGE_X + w, D_BOT)
    limg, _ = pf.shade(leaf, WOOD, k=0.75, ao=0.16, roundness=0.2, floor=0.22)
    # 门板竖纹
    for x in (D_HINGE_X + 3, D_HINGE_X + 7, D_HINGE_X + 11):
        if x < D_HINGE_X + w - 1:
            _put(limg, leaf, pf.rect(D_W, D_H, x, D_TOP, x, D_BOT) & leaf, WOOD[1])
    # 门把手：2x2 圆钮 + 1px 高光（大椭圆在 32px 下会散成十字）
    hx = D_HINGE_X + w - 2.2
    if hx > D_HINGE_X + 1.2:
        knob = pf.rect(D_W, D_H, hx, 26, hx + 1, 27) & leaf
        _put(limg, leaf, knob, GOLD[3])
        _put(limg, leaf, pf.rect(D_W, D_H, hx, 26, hx, 26) & leaf, GOLD[5])
    img[leaf] = limg[leaf]
    mask |= leaf

    spill = max(0.0, (t - 0.25) / 0.75)
    return img, mask, None, 0.0, (255, 196, 110), spill


def door():
    img, mask, _g, _s, _c, _sp = door_frame(0)
    return img, mask, None, 0.0, (255, 196, 110)


def door_frames(i: int, n: int = 6):
    img, mask, glow, gs, gc, _spill = door_frame(i, n)
    return img, mask, glow, gs, gc


def register_monsters(bestiary) -> None:
    bestiary.register(
        "chest_side", chest_side, palettes=(WOOD, IRON, GOLD),
        info={"zh": "宝箱（侧视）", "en": "Chest (side)", "material": "木箱 + 铁箍",
              "light": "左上 45°", "traits": "真旋转开盖 · 铰链在左侧"},
        anims=["idle", "open"],
    )
    bestiary.register_frames("chest_side", chest_side_frame, anim="open", count=6, ms=90)

    bestiary.register(
        "door", door, palettes=(WOOD, PLASTER, GOLD),
        info={"zh": "木门", "en": "Door", "material": "木门 + 石框",
              "light": "左上 45°", "traits": "竖向铰链 · 水平压缩"},
        anims=["idle", "open"],
    )
    bestiary.register_frames("door", door_frames, anim="open", count=6, ms=100)
