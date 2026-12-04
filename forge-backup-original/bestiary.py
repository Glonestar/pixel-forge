"""bestiary — monster specs built on pixelforge.

Design rules followed here:
  * 6-step hue-shifted ramps per material (shadows drift blue, lights drift yellow)
  * one light direction for the whole bestiary (upper-left), so the set feels coherent
  * hard ramp steps, no spray-can dither inside the forms
  * every feature (eyes, mouth, cracks) is placed on a pixel grid, not smeared by a filter
  * a modest ambient floor keeps the shadow side readable instead of collapsing to black
"""
from __future__ import annotations

import numpy as np

import pixelforge as pf

ART = 32  # art-space size (px)

# ------------------------------------------------------------------ palettes

SLIME = pf.ramp("#16281d", "#1d4632", "#2b6845", "#3d9259", "#63b86c", "#9ee08a", "#e8ffcb")
GOLD = pf.ramp("#3a2407", "#6b4512", "#9c6c1c", "#c8912f", "#e8bb55", "#ffe89a")
ROCK = pf.ramp("#241a17", "#3b2b25", "#584136", "#7a5b48", "#a17a5f", "#c9a181")
LAVA = pf.ramp("#5c1a06", "#c43c08", "#f2701c", "#ffa833", "#ffd873", "#fff6c2")
GHOST = pf.ramp("#151027", "#221a3c", "#332758", "#473776", "#5d4a97", "#7f6abc", "#ab97de")
CORE = pf.ramp("#07251d", "#0d5442", "#189070", "#3ed4a4", "#b4ffe3")

OUTLINE = (13, 9, 18)
EYE_DARK = (10, 8, 15)
EYE_WHITE = (246, 255, 242)


def _paste(img, mask, layer_mask, layer_img):
    img[layer_mask] = layer_img[layer_mask]
    mask |= layer_mask


def _dissolve(mask: np.ndarray, y0: int, y1: int, seed: float = 0.0) -> np.ndarray:
    """Chew away pixels near the bottom so the sprite frays into wisps."""
    yy, _ = pf.grid(*mask.shape)
    n = pf._hash_noise(*mask.shape, seed)
    t = np.clip((yy - y0) / max(y1 - y0, 1), 0.0, 1.0)
    keep = n > (t**1.9) * 0.95
    return mask & (keep | (yy < y0))


def _spike(w, h, cx, top, base_y, base_half):
    m = np.zeros((h, w), dtype=bool)
    for y in range(top, base_y + 1):
        t = (y - top) / max(base_y - top, 1)
        half = 0.4 + t * base_half
        m |= pf.rect(w, h, cx - half, y, cx + half, y)
    return m


# ------------------------------------------------------------------ slime king


def slime_king():
    w = h = ART
    body = pf.blob(w, h, 16, 21.5, 12.8, 11.4, wob=0.04, freq=3.0, seed=1.1, squash_bottom=1.45)
    body |= pf.blob(w, h, 7.6, 27.4, 3.6, 2.6, wob=0.1, seed=4.0)
    body |= pf.blob(w, h, 24.2, 27.8, 3.8, 2.8, wob=0.1, seed=7.0)
    body &= ~pf.rect(w, h, 0, 0, w, 8)
    # the flattened rim sheds isolated 1px islands; drop them before shading
    body = pf.despeckle(body, 2)

    img, _ = pf.shade(
        body, SLIME, light=(-0.5, -0.8, 0.5), k=1.0, gamma=1.0,
        ao=0.2, roundness=1.5, floor=0.2,
    )
    mask = body.copy()

    # bounce light along the lower rim (wet, translucent goo)
    rim = body & (pf.chamfer(body) <= 1.4)
    img[rim & (pf.grid(h, w)[0] > 23)] = SLIME[3]

    # --- crown -------------------------------------------------------------
    # The band reaches y=12 so it overlaps the body instead of hovering over it,
    # and its underside is dark gold (never near-black) so the two shapes read as
    # one silhouette rather than a hat floating above a slime.
    crown = pf.rect(w, h, 9, 9, 22, 12)
    crown |= _spike(w, h, 10.5, 5, 9, 1.8)
    crown |= _spike(w, h, 16.0, 3, 9, 2.0)
    crown |= _spike(w, h, 21.5, 5, 9, 1.8)
    cimg, _ = pf.shade(crown, GOLD, light=(-0.4, -0.85, 0.5), k=1.2, ao=0.12, roundness=0.5)
    cimg[pf.rect(w, h, 9, 12, 22, 12) & crown] = GOLD[1]
    cimg[pf.rect(w, h, 10, 9, 21, 9) & crown] = GOLD[4]
    gem = pf.ellipse(w, h, 16, 10.6, 1.6, 1.4) & crown
    cimg[gem] = (208, 38, 84)
    cimg[pf.ellipse(w, h, 15.6, 10.1, 0.7, 0.6) & crown] = (255, 150, 182)
    _paste(img, mask, crown, cimg)

    # contact shadow: the body sits *under* the crown, so ink the row below it
    _yy, _xx = pf.grid(h, w)
    contact = mask & ~crown & (_yy == 13) & (_xx >= 9) & (_xx <= 22)
    img[contact] = SLIME[1]

    # --- eyes: wide-set, glossy, catching the key light -------------------
    for ex in (11.0, 21.0):
        socket = pf.ellipse(w, h, ex, 17.8, 2.6, 2.9) & mask
        img[socket] = EYE_DARK
        img[pf.rect(w, h, ex - 1.2, 16.4, ex - 0.2, 17.6) & socket] = EYE_WHITE
        img[pf.rect(w, h, ex + 1.0, 19.2, ex + 1.6, 19.8) & socket] = (120, 168, 196)

    # --- mouth: wide shallow maw (a small round one read as a nose) --------
    maw = pf.ellipse(w, h, 16, 24.4, 3.4, 1.9) & mask
    img[maw] = (48, 17, 23)
    img[pf.ellipse(w, h, 16, 25.1, 2.3, 1.0) & maw] = (176, 88, 98)
    for fx in (14.7, 16.8):
        img[pf.rect(w, h, fx, 23.0, fx + 0.8, 24.2) & maw] = (238, 252, 228)

    # --- specular: one wet blob, one secondary ----------------------------
    img[pf.ellipse(w, h, 9.6, 14.6, 1.4, 0.8) & mask] = SLIME[6]
    img[pf.rect(w, h, 9.0, 14.0, 9.6, 14.0) & mask] = (255, 255, 255)
    img[pf.ellipse(w, h, 22.4, 16.2, 0.8, 0.5) & mask] = SLIME[5]

    glow = pf.ellipse(w, h, 11.0, 17.8, 2.6, 2.9) | pf.ellipse(w, h, 21.0, 17.8, 2.6, 2.9)
    return img, mask, glow & mask, 0.3, (150, 255, 190)


# ------------------------------------------------------------------ magma golem


def magma_golem():
    w = h = ART
    m = np.zeros((h, w), dtype=bool)
    m |= pf.rect(w, h, 12, 4, 20, 6)     # skull cap
    m |= pf.rect(w, h, 11, 6, 21, 13)    # head block
    m |= pf.rect(w, h, 13, 13, 19, 15)   # neck
    m |= pf.rect(w, h, 5, 14, 11, 21)    # left shoulder slab
    m |= pf.rect(w, h, 21, 14, 27, 21)   # right shoulder slab
    m |= pf.rect(w, h, 11, 14, 21, 23)   # chest
    m |= pf.rect(w, h, 13, 23, 19, 26)   # waist
    m |= pf.rect(w, h, 3, 20, 6, 28)     # left arm
    m |= pf.rect(w, h, 2, 28, 7, 31)     # left fist
    m |= pf.rect(w, h, 26, 20, 29, 28)   # right arm
    m |= pf.rect(w, h, 25, 28, 30, 31)   # right fist
    m |= pf.rect(w, h, 10, 26, 14, 31)   # left leg
    m |= pf.rect(w, h, 18, 26, 22, 31)   # right leg

    img, _ = pf.shade(
        m, ROCK, light=(-0.45, -0.78, 0.5), k=0.85, gamma=1.2,
        ao=0.14, tex=0.02, seed=5.0, roundness=0.7, floor=0.14,
    )

    # --- lava cracks: short, irregular, solid 1px channels -----------------
    # They are clipped below y=15: the old set ran (12,8)->(14,10) straight
    # across the cheeks and turned the whole head into an orange smear.
    cracks = np.zeros((h, w), dtype=bool)
    for pts in (
        ((15, 17), (13, 19)),
        ((19, 16), (20, 18), (19, 20)),
        ((15, 21), (16, 23)),
        ((8, 17), (6, 18)),
        ((24, 18), (26, 19)),
    ):
        for a, b in zip(pts, pts[1:]):
            cracks |= pf.line((h, w), a[0], a[1], b[0], b[1], t=1.0)
    yy, xx = pf.grid(h, w)
    cracks &= m & (yy >= 15)
    img[cracks] = LAVA[2]
    img[cracks & ((xx + yy) % 5 == 0)] = LAVA[3]

    # --- face: heavy brow, two ember sockets, deliberately no mouth --------
    # An 8-row head cannot hold brow + eyes + mouth. The old 1px chin slit read
    # as a smear; a brow band and a jaw shadow frame the eyes instead.
    img[pf.rect(w, h, 11, 7, 21, 8) & m] = ROCK[2]
    for ex in (13.4, 18.6):
        socket = pf.ellipse(w, h, ex, 10.0, 2.0, 1.7) & m
        img[socket] = (26, 11, 7)
        img[pf.ellipse(w, h, ex, 10.1, 1.2, 1.1) & m] = LAVA[3]
        img[pf.rect(w, h, ex - 0.2, 9.2, ex + 0.2, 9.4) & m] = LAVA[4]
    img[pf.rect(w, h, 11, 13, 21, 13) & m] = ROCK[1]   # jaw / head-chest split

    glow = cracks | pf.ellipse(w, h, 13.4, 10.0, 1.3, 1.2) | pf.ellipse(w, h, 18.6, 10.0, 1.3, 1.2)
    return img, m, glow & m, 0.55, (255, 140, 40)


# --------------------------------------------------------------------- wraith


def wraith():
    w = h = ART
    hood = pf.blob(w, h, 16, 12.5, 8.2, 9.0, wob=0.05, freq=3.0, seed=2.4)
    body = pf.blob(w, h, 16, 22.0, 6.8, 9.5, wob=0.08, freq=3.2, seed=5.5)
    m = hood | body
    m &= ~pf.rect(w, h, 0, 0, w, 4)

    # tattered hem: deliberate triangular notches, then a light fray
    for cx, depth in ((6, 4), (11, 3), (16, 5), (21, 3), (26, 4)):
        for d in range(depth):
            m &= ~pf.rect(w, h, cx - d, 32 - depth + d, cx + d, 31)
    # kill the 1px blob-rim spikes *before* fraying, so the intentional wisps
    # created below survive while the accidental antenna on the hood does not
    m = pf.despeckle(m, 2)
    m = _dissolve(m, 24, 32, seed=9.0)
    img, _ = pf.shade(
        m, GHOST, light=(-0.45, -0.75, 0.5), k=1.05, gamma=1.0,
        ao=0.22, roundness=1.3, floor=0.24,
    )

    # hood cavity: a void with two burning eyes
    cell = pf.ellipse(w, h, 16, 12.8, 5.2, 4.8) & m
    img[cell] = (7, 5, 14)
    rim = cell & ~pf.ellipse(w, h, 16, 13.0, 4.2, 3.9)
    img[rim] = (26, 20, 46)

    for ex in (13.8, 18.2):
        socket = pf.ellipse(w, h, ex, 12.6, 1.25, 1.55) & cell
        img[socket] = CORE[2]
        img[pf.ellipse(w, h, ex, 12.4, 0.7, 0.9) & cell] = CORE[4]

    # shoulder rim light: only the upper-left arc, one pixel wide
    yy, xx = pf.grid(h, w)
    edge_band = m & (pf.chamfer(m) <= 1.2)
    img[edge_band & (yy < 15) & (xx < 16)] = GHOST[4]

    glow = pf.ellipse(w, h, 13.8, 12.6, 1.7, 2.0) | pf.ellipse(w, h, 18.2, 12.6, 1.7, 2.0)
    return img, m, glow & m, 0.85, (150, 225, 255)


DESIGNERS = {"slime_king": slime_king, "magma_golem": magma_golem, "wraith": wraith}

MONSTERS = ["slime_king", "magma_golem", "wraith"]

# Custom per-frame animations. The built-in ANIMS in forge.py are procedural and
# body-plan agnostic (squash/bob on the whole sprite), which cannot open a lid or
# swing a door: those need the *shape* to change between frames. A designer that
# needs that registers a frame function instead:
#
#     def chest_open(i):            # i = 0 .. count-1
#         return img, mask, glow, glow_strength, glow_colour
#     bestiary.register_frames("chest", chest_open, anim="open", count=6, ms=90)
#
# forge.py prefers these over the procedural animation for the same name+anim.
FRAMES: dict[str, dict] = {}

# Optional per-asset animation whitelist. A chest has no business walking, so an
# asset can say which animations make sense for it; ``--anims all`` then honours
# that instead of stamping every procedural cycle onto every sprite.
ANIM_SCOPE: dict[str, list[str]] = {}


def register_frames(name: str, fn, anim: str = "open", count: int = 6,
                    ms: int = 90) -> None:
    FRAMES.setdefault(name, {})[anim] = {"fn": fn, "count": count, "ms": ms}

# Each designer returns (rgb, mask, glow_mask|None, glow_strength, glow_colour).

PALETTES = {
    "slime_king": (SLIME, GOLD),
    "magma_golem": (ROCK, LAVA),
    "wraith": (GHOST, CORE),
}

INFO = {
    "slime_king": {
        "zh": "史莱姆王",
        "en": "Slime King",
        "material": "半透明胶质",
        "light": "左上 45° · 底部反弹光",
        "traits": "王冠 · 湿面高光 · 小尖牙",
    },
    "magma_golem": {
        "zh": "熔岩魔像",
        "en": "Magma Golem",
        "material": "粗凿岩块",
        "light": "左上 45° · 裂隙自发光",
        "traits": "驼背巨肩 · 短腿 · 剪影像蛮力",
    },
    "wraith": {
        "zh": "幽魂",
        "en": "Wraith",
        "material": "破布兜帽 + 湮散下摆",
        "light": "左上 45° · 青焰眼",
        "traits": "锯齿消融裙边 · 兜帽空洞",
    },
}


def register(name: str, designer, palettes, info, anims=None) -> None:
    """Add a monster at runtime without editing this file.

    ``anims`` optionally restricts which animations apply to this asset.
    """
    DESIGNERS[name] = designer
    PALETTES[name] = palettes
    INFO[name] = info
    if anims is not None:
        ANIM_SCOPE[name] = list(anims)
    if name not in MONSTERS:
        MONSTERS.append(name)


def build(name: str):
    return DESIGNERS[name]()
