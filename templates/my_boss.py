"""my_boss.py — 64×64 大画布验证用的怪物包（--extra 挂载）。

证明管线本身与尺寸无关：原语都收 (w, h)，只有坐标要按画布放大。
"""
from __future__ import annotations

import numpy as np

import pixelforge as pf

ART = 64

SLIME = pf.ramp("#16281d", "#1d4632", "#2b6845", "#3d9259", "#63b86c", "#9ee08a", "#e8ffcb")
GOLD = pf.ramp("#3a2407", "#6b4512", "#9c6c1c", "#c8912f", "#e8bb55", "#ffe89a")


def _taper(w, h, cx, y0, y1, half0, half1):
    m = np.zeros((h, w), dtype=bool)
    for y in range(y0, y1 + 1):
        t = (y - y0) / max(y1 - y0, 1)
        m |= pf.rect(w, h, cx - (half0 + (half1 - half0) * t), y,
                     cx + (half0 + (half1 - half0) * t), y)
    return m


def slime_boss():
    w = h = 64
    body = pf.despeckle(pf.blob(w, h, 32, 42, 25.0, 22.0, wob=0.035, freq=3.0,
                                seed=1.3, squash_bottom=1.40), 2)
    img, _ = pf.shade(body, SLIME, k=1.0, ao=0.2, roundness=1.5, floor=0.2)
    yy, xx = pf.grid(h, w)
    img[body & (pf.chamfer(body) <= 2.0) & (yy > 46)] = SLIME[3]

    crown = pf.rect(w, h, 18, 18, 46, 24)
    for cx, top, half in ((21, 10, 4.0), (32, 6, 4.5), (43, 10, 4.0)):
        crown |= _taper(w, h, cx, top, 19, 0.6, half + 0.6)
    cimg, _ = pf.shade(crown, GOLD, light=(-0.4, -0.85, 0.5), k=1.2, ao=0.12, roundness=0.5)
    cimg[pf.rect(w, h, 18, 24, 46, 24) & crown] = GOLD[1]
    cimg[pf.rect(w, h, 20, 18, 44, 18) & crown] = GOLD[4]
    gem = pf.ellipse(w, h, 32, 21.5, 3.2, 2.8) & crown
    cimg[gem] = (208, 38, 84)
    cimg[pf.ellipse(w, h, 31.2, 20.5, 1.4, 1.2) & crown] = (255, 150, 182)
    img = np.where(crown[..., None], cimg, img)
    mask = body | crown
    img[mask & ~crown & (yy == 26) & (xx >= 18) & (xx <= 46)] = SLIME[1]

    for ex in (22.0, 42.0):
        socket = pf.ellipse(w, h, ex, 35.5, 5.0, 5.6) & mask
        img[socket] = (10, 8, 15)
        img[pf.rect(w, h, ex - 2.4, 32.6, ex - 0.4, 35.2) & socket] = (246, 255, 242)
        img[pf.rect(w, h, ex + 2.0, 38.4, ex + 3.2, 39.4) & socket] = (120, 168, 196)

    maw = pf.ellipse(w, h, 32, 48.8, 6.8, 3.8) & mask
    img[maw] = (48, 17, 23)
    img[pf.ellipse(w, h, 32, 50.2, 4.6, 2.0) & maw] = (176, 88, 98)
    for fx in (29.4, 33.6):
        img[pf.rect(w, h, fx, 46.0, fx + 1.6, 48.4) & maw] = (238, 252, 228)

    glow = pf.ellipse(w, h, 22.0, 35.5, 5.0, 5.6) | pf.ellipse(w, h, 42.0, 35.5, 5.0, 5.6)
    return img, mask, glow & mask, 0.5, (150, 255, 190)


def register_monsters(bestiary) -> None:
    bestiary.register(
        "slime_boss", slime_boss,
        palettes=(SLIME, GOLD),
        info={"zh": "史莱姆王·大", "en": "Slime Boss", "material": "胶质 64px",
              "light": "左上 45°", "traits": "64×64 大画布验证"},
    )
