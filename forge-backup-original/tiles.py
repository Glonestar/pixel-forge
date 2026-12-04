"""tiles.py — seamless, tileable material textures for ground and walls.

The whole point is the seam. Every operation here is wrap-safe:

* the noise lattice wraps modulo its own cell count, so the field is continuous
  across the tile border by construction;
* gradients use ``np.roll`` rather than a padded filter;
* quantisation is pointwise, so it cannot introduce a border.

Contrast this with ``pf.shade()``, which is built for sprites: its distance field
grows from the mask border and its blur uses edge padding, so it can never tile.
That is why this module has its own shading path instead of reusing it.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

import pixelforge as pf


# --------------------------------------------------------------------- noise


def _lattice(i, j, seed):
    """Deterministic value at integer lattice point (i, j)."""
    n = np.sin(i * 127.1 + j * 311.7 + seed * 74.7) * 43758.5453
    return n - np.floor(n)


def tile_noise(size: int, cells: int = 8, octaves: int = 4,
               persistence: float = 0.5, seed: float = 0.0) -> np.ndarray:
    """Multi-octave value noise in [0,1), seamless on both axes.

    ``cells`` is the lattice resolution at octave 0; each octave doubles it and
    every octave wraps modulo its own cell count, which is what keeps the tile
    seamless no matter how many octaves are summed.
    """
    total = np.zeros((size, size), np.float64)
    amp, norm = 1.0, 0.0
    g = (np.arange(size) + 0.5) / size
    for o in range(octaves):
        c = max(2, int(round(cells * 2 ** o)))
        s = seed + o * 13.719
        t = g * c
        i0 = np.floor(t).astype(int)
        f = t - i0
        f = f * f * (3 - 2 * f)                    # smoothstep
        a0, a1 = i0 % c, (i0 + 1) % c
        x0, x1 = a0[None, :], a1[None, :]
        y0, y1 = a0[:, None], a1[:, None]
        fx, fy = f[None, :], f[:, None]
        v00, v01 = _lattice(y0, x0, s), _lattice(y0, x1, s)
        v10, v11 = _lattice(y1, x0, s), _lattice(y1, x1, s)
        top = v00 * (1 - fx) + v01 * fx
        bot = v10 * (1 - fx) + v11 * fx
        total += amp * (top * (1 - fy) + bot * fy)
        norm += amp
        amp *= persistence
    return total / norm


# ----------------------------------------------------------------- materials


MATERIALS = {
    "grass": dict(
        zh="草地", ramp=pf.ramp("#0f1c10", "#172b16", "#20391b", "#2c4a21",
                                "#3b5f28", "#4f7833", "#6a9442"),
        cells=6, octaves=4, persistence=0.55, seed=1.0, relief=2.6, speckle=0.10,
    ),
    "dirt": dict(
        zh="泥土", ramp=pf.ramp("#1a120c", "#241a12", "#31241a", "#40301f",
                                "#513d27", "#634b30"),
        cells=4, octaves=5, persistence=0.52, seed=7.0, relief=2.2, speckle=0.06,
    ),
    "stone": dict(
        zh="石地", ramp=pf.ramp("#15161a", "#20242a", "#2d333b", "#3c444e",
                                "#4f5864", "#646e7c"),
        cells=5, octaves=5, persistence=0.58, seed=3.5, relief=3.2, speckle=0.04,
    ),
    "sand": dict(
        zh="沙地", ramp=pf.ramp("#2a2213", "#3a2f1c", "#4c3f27", "#5f5032",
                                "#73613e", "#8a764b"),
        cells=7, octaves=4, persistence=0.45, seed=11.0, relief=1.8, speckle=0.05,
    ),
    "water": dict(
        zh="水面", ramp=pf.ramp("#0b1a2a", "#102a45", "#163d60", "#1e537c",
                                "#2a6d9a", "#3f8bb8"),
        cells=6, octaves=5, persistence=0.62, seed=5.0, relief=1.9, speckle=0.03,
        # 整数波数 ⇒ 正好整数个周期铺满一块 ⇒ 环绕安全
        ripple=(2, 1, 0.055),
    ),
}


def material(name: str, size: int = 64, steps: int | None = None,
             light=(-0.55, -0.72)) -> np.ndarray:
    """Render one seamless material tile as an (h,w,3) uint8 array."""
    spec = MATERIALS[name]
    if steps is None:
        steps = pf.ramp_steps_for((size, size))
    cols = pf.expand_ramp(spec["ramp"], steps)

    n = tile_noise(size, spec["cells"], spec["octaves"], spec["persistence"], spec["seed"])

    # wrap-safe gradient -> fake relief under a fixed light
    gx = (np.roll(n, -1, axis=1) - np.roll(n, 1, axis=1)) * 0.5
    gy = (np.roll(n, -1, axis=0) - np.roll(n, 1, axis=0)) * 0.5
    L = np.array(light, dtype=np.float64)
    L /= np.linalg.norm(L)
    inten = 0.55 + spec["relief"] * (gx * L[0] + gy * L[1])
    inten = np.clip(inten, 0.0, 1.0)
    inten = inten * (0.72 + 0.28 * n)              # height-driven ambient occlusion

    if spec.get("ripple"):
        kx, ky, amp = spec["ripple"]
        xs = np.arange(size)[None, :]
        ys = np.arange(size)[:, None]
        inten = inten + amp * np.sin(2 * np.pi * (xs * kx + ys * ky) / size)
        inten = np.clip(inten, 0.0, 1.0)

    # quantise with Bayer dithering only at the band boundary
    q = np.clip(inten, 0.0, 1.0) * (steps - 1)
    lo = np.floor(q).astype(int)
    frac = q - lo
    yb = np.arange(size)[:, None] % 4
    xb = np.arange(size)[None, :] % 4
    thr = pf.BAYER[yb, xb]
    idx = np.clip(lo + (frac > 0.5 + (thr - 0.5) * 0.5), 0, steps - 1)
    img = np.array(cols, dtype=np.uint8)[idx]

    if spec.get("speckle"):
        sp = tile_noise(size, spec["cells"] * 4, 2, 0.5, spec["seed"] + 31.0)
        sel = sp > (1.0 - spec["speckle"])
        img[sel] = cols[min(len(cols) - 1, int(len(cols) * 0.88))]
    return img


# ------------------------------------------------------------------ checks


def tile_preview(img: np.ndarray, n: int = 3) -> Image.Image:
    """N x N repeat, for eyeballing seams the way the engine will show them."""
    return Image.fromarray(np.tile(img, (n, n, 1)), "RGB")


def seam_ratio(img: np.ndarray) -> float:
    """Wrap-edge step size divided by the interior step size.

    ~1.0 means the border looks like any other row/column, i.e. seamless.
    A value well above 1 means a visible seam.
    """
    a = img.astype(np.int16)
    seam = np.abs(a[:, 0] - a[:, -1]).mean() + np.abs(a[0, :] - a[-1, :]).mean()
    inner = np.abs(a[:, 1:] - a[:, :-1]).mean() + np.abs(a[1:, :] - a[:-1, :]).mean()
    return float(seam / max(inner, 1e-6))


def write_tiles(out: Path, names, size: int = 64, steps: int | None = None):
    """Write tiles, 3x3 tiling previews and tiles.json. Returns the manifest."""
    tdir = out / "tiles"
    tdir.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for name in names:
        img = material(name, size, steps)
        Image.fromarray(img, "RGB").save(tdir / f"{name}_{size}.png")
        tile_preview(img, 3).save(tdir / f"{name}_{size}_3x3.png")
        ratio = seam_ratio(img)
        manifest[name] = {
            "file": f"tiles/{name}_{size}.png",
            "preview": f"tiles/{name}_{size}_3x3.png",
            "size": [size, size],
            "seamless": ratio < 1.35,
            "seam_ratio": round(ratio, 3),
            "zh": MATERIALS[name]["zh"],
            "steps": steps or pf.ramp_steps_for((size, size)),
            "palette": ["#%02x%02x%02x" % c for c in MATERIALS[name]["ramp"]],
        }
        print(f"  tile {name}: {size}x{size}  seam_ratio={ratio:.2f}  "
              f"{'seamless' if ratio < 1.35 else 'SEAM!'}")
    (out / "tiles.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest
