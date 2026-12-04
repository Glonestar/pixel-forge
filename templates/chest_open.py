"""chest_open.py — 宝箱开盖（结构性逐帧动画）。

这是对"整块 squash/bob"的一次压力测试：开盖改变的是**剪影结构**，不是体积。
所以走 `register_frames` 逐帧自定义，而不是 ANIMS 里的程序化动画。

盖子用"上边固定、下边抬起"的压缩来表现转轴：箱子后沿是轴，前沿抬起来，
投影高度变小。整块上移是错的——那看起来像箱子在跳。
"""
from __future__ import annotations

import numpy as np
from PIL import Image

import pixelforge as pf

W = H = 32

WOOD = pf.ramp("#140d06", "#2a1c0e", "#422c16", "#5c3e1f", "#79542b", "#96693a")
IRON = pf.ramp("#141821", "#2b3444", "#46536b", "#6d7d99", "#9aabc4", "#cfdcee")
GOLD = pf.ramp("#3a2606", "#6b4810", "#9c6c1c", "#c8912f", "#e8bb55", "#ffe89a")
CAVITY = (26, 16, 10)


def _put(img, mask, sel, colour):
    img[sel & mask] = colour


def _top_squash(img, mask, sy, dx=0, dy=0):
    """按 bbox 顶边锚定压缩——盖子前沿抬起、后沿不动。"""
    ys, xs = np.where(mask)
    if len(ys) == 0:
        return img, mask
    y0, y1 = ys.min(), ys.max() + 1
    x0, x1 = xs.min(), xs.max() + 1
    ch, cw = y1 - y0, x1 - x0
    nh = max(1, int(round(ch * sy)))
    crop = np.dstack([img[y0:y1, x0:x1], (mask[y0:y1, x0:x1] * 255).astype(np.uint8)])
    small = np.asarray(Image.fromarray(crop, "RGBA").resize((cw, nh), Image.NEAREST))
    out = np.zeros((H, W, 3), dtype=np.uint8)
    out_mask = np.zeros((H, W), dtype=bool)
    oy, ox = y0 + dy, x0 + dx
    for yy in range(nh):
        ty = oy + yy
        if not (0 <= ty < H):
            continue
        for xx in range(cw):
            tx = ox + xx
            if 0 <= tx < W and small[yy, xx, 3] > 127:
                out[ty, tx] = small[yy, xx, :3]
                out_mask[ty, tx] = True
    return out, out_mask


def _build():
    """返回 (img, mask, lid_img, lid_mask)。箱子与内腔先合好，盖子单独拿出去动。"""
    box = pf.rect(W, H, 5, 16, 26, 27)
    box = pf.despeckle(box, 2)
    img, _ = pf.shade(box, WOOD, k=0.85, ao=0.2, roundness=0.35, floor=0.2)

    # 内腔：永远存在，只是被盖子挡住
    cavity = pf.rect(W, H, 7, 12, 24, 16)
    _put(img, box | cavity, cavity, CAVITY)
    _put(img, box | cavity, pf.rect(W, H, 7, 12, 24, 12) & cavity, (14, 8, 6))  # 腔口加深
    # 金币：分开摆，中间留暗缝，否则 4px 高的腔里会糊成一条亮带
    for cx, r in ((10.0, 1.7), (13.6, 1.9), (17.2, 1.8), (20.6, 1.6)):
        coin = pf.ellipse(W, H, cx, 14.8, r, r * 0.62) & cavity
        _put(img, box | cavity, coin, GOLD[2])
        _put(img, box | cavity, pf.ellipse(W, H, cx - 0.5, 14.4, r * 0.55, r * 0.28) & cavity, GOLD[4])
        _put(img, box | cavity, pf.ellipse(W, H, cx - 0.6, 14.2, 0.5, 0.4) & cavity, GOLD[5])
    # 箱体细节：铁箍 + 上沿
    for bx in (9.0, 21.0):
        _put(img, box, pf.rect(W, H, bx, 16, bx + 1, 27), IRON[3])
        _put(img, box, pf.rect(W, H, bx, 16, bx, 27), IRON[4])
    _put(img, box, pf.rect(W, H, 5, 16, 26, 17) & box, WOOD[1])

    # 盖子：拱顶矩形
    lid = pf.rect(W, H, 5, 12, 26, 16)
    lid |= pf.ellipse(W, H, 16, 11.5, 10.5, 4.2)
    lid = pf.despeckle(lid, 2)
    limg, _ = pf.shade(lid, WOOD, k=1.0, ao=0.18, roundness=0.8, floor=0.2)
    for bx in (9.0, 21.0):
        _put(limg, lid, pf.rect(W, H, bx, 8, bx + 1, 16) & lid, IRON[3])
        _put(limg, lid, pf.rect(W, H, bx, 5, bx, 16) & lid, IRON[4])
    _put(limg, lid, pf.rect(W, H, 5, 15, 26, 16) & lid, WOOD[1])   # 盖沿

    return img, box | cavity, limg, lid


_BASE = _build()


def chest_frame(i: int):
    """6 帧：0 关闭 → 5 全开。"""
    lifts = (0.94, 0.94, 0.86, 0.76, 0.68, 0.68)
    shifts = (0, 0, -1, -2, -2, -2)
    lift, dy = lifts[min(i, len(lifts) - 1)], shifts[min(i, len(shifts) - 1)]

    base_img, base_mask, lid_img, lid_mask = _BASE
    l2_img, l2_mask = _top_squash(lid_img, lid_mask, lift, dy=dy)

    img = base_img.copy()
    img[l2_mask] = l2_img[l2_mask]
    mask = base_mask | l2_mask

    open_amount = 0 if i == 0 else (i + 1) / 6.0
    glow = pf.rect(W, H, 7, 12, 24, 16) & base_mask & ~l2_mask
    strength = round(0.18 + 0.27 * open_amount, 2) if i else 0.0
    return img, mask, glow, strength, (255, 196, 110)


def chest():
    img, mask, _g, _s, _c = chest_frame(0)
    return img, mask, None, 0.0, (255, 196, 110)


def register_monsters(bestiary) -> None:
    bestiary.register(
        "chest", chest, palettes=(WOOD, IRON, GOLD),
        info={"zh": "宝箱", "en": "Chest", "material": "木箱 + 铁箍",
              "light": "左上 45°", "traits": "内腔金币 · 开盖动画"},
        # 箱子不会走路：--anims all 时只出这两段
        anims=["idle", "open"],
    )
    bestiary.register_frames("chest", chest_frame, anim="open", count=6, ms=90)
