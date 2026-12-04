"""decor.py — deterministic small motifs stamped on interior terrain tiles.

Why not just ship several seed variants of the material? Because a different
noise seed is a *different texture*: two such tiles placed side by side show a
discontinuity at their shared border (measured: seam/interior pixel-difference
ratio ≈ 1.6, versus ≈ 1.0 for the seamless single tile). Swapping the base
material therefore trades one artefact (repetition) for another (visible seams).

So the base material stays byte-identical on every tile — continuity is never
broken — and repetition is broken by a few small motifs placed by a hash of the
tile coordinate. The same coordinate always yields the same motif, so a map
renders identically on every run.

Motifs keep a margin from the tile border: a flower cut in half at the edge
would read as a glitch, and it could not continue into the neighbour tile.
"""
from __future__ import annotations

import numpy as np


def _hash01(x: float, y: float, seed: float) -> float:
    n = np.sin(x * 12.9898 + y * 78.233 + seed * 37.719) * 43758.5453
    return float(n - np.floor(n))


def _put(rgba, x, y, colour):
    h, w = rgba.shape[:2]
    if 0 <= x < w and 0 <= y < h and rgba[y, x, 3] > 0:
        rgba[y, x, :3] = colour
        return True
    return False


def _bar(rgba, x, y, dx, dy, colour):
    _put(rgba, x, y, colour)
    _put(rgba, x + dx, y + dy, colour)


# Each motif: (rgba, x, y, h2, h3, ramp) -> None
def _tuft(rgba, x, y, h2, h3, ramp):
    c = ramp[5]
    _put(rgba, x, y, c)
    _put(rgba, x, y - 1, c)
    _put(rgba, x + 1, y, c)
    _put(rgba, x + 1, y - 2, c)
    _put(rgba, x - 1, y, c)


def _flower(rgba, x, y, h2, h3, ramp):
    petal = (255, 250, 210) if h2 > 0.5 else (235, 180, 210)
    _put(rgba, x, y - 1, petal)
    _put(rgba, x - 1, y - 1, petal)
    _put(rgba, x + 1, y - 1, petal)
    _put(rgba, x, y - 2, petal)
    _put(rgba, x, y, ramp[3])


def _clump(rgba, x, y, h2, h3, ramp):
    c = ramp[1]
    _put(rgba, x, y, c)
    _put(rgba, x + 1, y, c)
    if h3 > 0.5:
        _put(rgba, x + 1, y - 1, c)


def _pebble(rgba, x, y, h2, h3, ramp):
    c = ramp[4]
    _put(rgba, x, y, c)
    _put(rgba, x + 1, y, c)
    _put(rgba, x, y + 1, c)
    _put(rgba, x + 1, y + 1, ramp[2])


def _crack(rgba, x, y, h2, h3, ramp):
    c = ramp[0]
    _put(rgba, x, y, c)
    _put(rgba, x + 1, y + 1, c)
    if h2 > 0.5:
        _put(rgba, x + 1, y + 2, c)
    if h3 > 0.6:
        _put(rgba, x + 2, y + 1, c)


def _moss(rgba, x, y, h2, h3, ramp):
    c = (74, 96, 58)
    _put(rgba, x, y, c)
    _put(rgba, x + 1, y, c)
    if h2 > 0.5:
        _put(rgba, x, y + 1, c)


def _ripple(rgba, x, y, h2, h3, ramp):
    c = ramp[2]
    _put(rgba, x, y, c)
    _put(rgba, x + 1, y, c)
    _put(rgba, x + 2, y, c)


def _sparkle(rgba, x, y, h2, h3, ramp):
    c = ramp[5]
    _put(rgba, x, y, c)
    if h2 > 0.6:
        _put(rgba, x - 1, y, c)
        _put(rgba, x + 1, y, c)


DECOR = {
    "grass": dict(density=0.42, slots=3, motifs=[_tuft, _tuft, _flower, _clump]),
    "dirt":  dict(density=0.34, slots=3, motifs=[_pebble, _pebble, _crack]),
    "stone": dict(density=0.30, slots=2, motifs=[_crack, _moss]),
    "sand":  dict(density=0.28, slots=3, motifs=[_ripple, _pebble]),
    "water": dict(density=0.22, slots=2, motifs=[_sparkle, _ripple]),
}


def decorate(rgba: np.ndarray, material: str, tx: int, ty: int,
             seed: float = 0.0, ramp=None, scale: float = 1.0) -> np.ndarray:
    """Stamp motifs onto one interior tile. Returns a new array."""
    spec = DECOR.get(material)
    if not spec or ramp is None:
        return rgba
    out = rgba.copy()
    h, w = out.shape[:2]
    margin = max(3, int(round(h * 0.12)))
    out_density = spec["density"] * scale

    for k in range(spec["slots"]):
        h1 = _hash01(tx * 31.0 + k * 7.0, ty * 17.0 + k * 3.0, seed + k * 2.3)
        if h1 > out_density:
            continue
        h2 = _hash01(tx * 13.0 + k * 5.0, ty * 41.0 + k * 11.0, seed + 11.7)
        h3 = _hash01(tx * 7.0 + k * 13.0, ty * 23.0 + k * 17.0, seed + 23.1)
        span = max(w - margin * 2, 1)
        px = margin + int(h2 * span)
        py = margin + 3 + int(h3 * max(span - 6, 1))
        motif = spec["motifs"][int(h1 * 9973) % len(spec["motifs"])]
        motif(out, px, py, h2, h3, ramp)
    return out
