"""pixelforge — a small procedural pixel-art renderer for retro RPG sprites.

Pipeline per sprite:
    shape mask  ->  chamfer distance field  ->  fake normals  ->  light dot
    ->  palette ramp quantisation with 4x4 ordered dithering
    ->  detail stamps  ->  1px hard outline  ->  nearest upscale  ->  glow bloom

Everything is deterministic: same spec, same pixels.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageFilter

# ---------------------------------------------------------------- colour utils


def rgb(s: str) -> tuple[int, int, int]:
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def ramp(*hexes: str) -> list[tuple[int, int, int]]:
    """A ramp runs dark -> light. Index 0 is the deepest shadow."""
    return [rgb(h) for h in hexes]


def expand_ramp(cols, steps: int):
    """Resample a ramp to ``steps`` entries by interpolating adjacent colours.

    A 6-step ramp is right for 32x32 but reads as contour lines at 64x64 and
    above: the distance field is continuous, so every quantisation boundary
    becomes a visible ring. Adding steps is the fix, and interpolating the
    author's own ramp keeps the hue shift they chose.
    """
    if steps <= len(cols):
        return list(cols)
    n = len(cols) - 1
    out = []
    for i in range(steps):
        t = i / (steps - 1) * n
        j = min(int(t), n - 1)
        f = t - j
        a = np.array(cols[j], dtype=np.float64)
        b = np.array(cols[j + 1], dtype=np.float64)
        out.append(tuple(int(round(v)) for v in a + (b - a) * f))
    return out


def ramp_steps_for(shape, base: int = 6, cap: int = 16) -> int:
    """How many quantisation steps a canvas of this size wants.

    Deliberately leaves anything under 40px at ``base`` so existing 32x32 art
    stays pixel-identical; from there it grows with the diagonal.
    """
    h, w = shape
    if max(h, w) < 40:
        return base
    return int(min(cap, max(base, round(4 + math.sqrt(h * w) / 16))))


# 4x4 Bayer matrix, normalised to [0, 1)
BAYER = np.array(
    [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], dtype=np.float64
) / 16.0


# ---------------------------------------------------------------- shape masks


def grid(h: int, w: int):
    return np.mgrid[0:h, 0:w]


def ellipse(w: int, h: int, cx: float, cy: float, rx: float, ry: float) -> np.ndarray:
    yy, xx = grid(h, w)
    return ((xx - cx) / max(rx, 1e-6)) ** 2 + ((yy - cy) / max(ry, 1e-6)) ** 2 <= 1.0


def blob(
    w: int,
    h: int,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    wob: float = 0.0,
    freq: float = 4.0,
    seed: float = 0.0,
    squash_bottom: float = 1.0,
) -> np.ndarray:
    """Ellipse with an organic wobbling rim.

    squash_bottom > 1 flattens the lower half (slime puddles, golem feet).
    """
    yy, xx = grid(h, w)
    ny = (yy - cy) / max(ry, 1e-6)
    nx = (xx - cx) / max(rx, 1e-6)
    if squash_bottom != 1.0:
        ny = np.where(ny > 0, ny * squash_bottom, ny)
    ang = np.arctan2(ny, nx)
    f = nx**2 + ny**2
    n = (
        np.sin(ang * freq + seed)
        + 0.55 * np.sin(ang * freq * 2.0 + seed * 1.7 + 1.1)
        + 0.3 * np.sin(ang * freq * 3.0 + seed * 2.3)
    )
    return f <= 1.0 + wob * n


def rect(w: int, h: int, x0: float, y0: float, x1: float, y1: float) -> np.ndarray:
    yy, xx = grid(h, w)
    return (xx >= x0) & (xx <= x1) & (yy >= y0) & (yy <= y1)


def union(*masks: np.ndarray) -> np.ndarray:
    out = masks[0].copy()
    for m in masks[1:]:
        out |= m
    return out


def minus(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return a & ~b


def despeckle(mask: np.ndarray, min_neighbors: int = 2) -> np.ndarray:
    """Drop pixels with fewer than ``min_neighbors`` orthogonal neighbours.

    A flattened blob rim (``squash_bottom``) can shed isolated 1px islands that
    survive as detached green squares under the sprite. Intentional 1px detail
    (a frayed hem) must not be filtered, so this is opt-in per designer.
    """
    p = np.pad(mask, 1, mode="constant", constant_values=False)
    n = (
        p[:-2, 1:-1].astype(np.int16)
        + p[2:, 1:-1].astype(np.int16)
        + p[1:-1, :-2].astype(np.int16)
        + p[1:-1, 2:].astype(np.int16)
    )
    return mask & (n >= min_neighbors)


def line(mask_shape, x0, y0, x1, y1, t=1.0):
    """Rasterise a 1px (or t-wide) line as a mask."""
    h, w = mask_shape
    yy, xx = grid(h, w)
    dx, dy = x1 - x0, y1 - y0
    ln = max((dx * dx + dy * dy) ** 0.5, 1e-6)
    # distance from each pixel to the segment
    tt = np.clip(((xx - x0) * dx + (yy - y0) * dy) / (ln * ln), 0, 1)
    px, py = x0 + tt * dx, y0 + tt * dy
    d = np.hypot(xx - px, yy - py)
    return d <= t * 0.5


# ---------------------------------------------------------------- shading core


def chamfer(mask: np.ndarray) -> np.ndarray:
    """Distance from every inside pixel to the nearest outside pixel (in px)."""
    h, w = mask.shape
    INF = 1e6
    d = np.where(mask, INF, 0.0)
    for y in range(h):
        row = d[y]
        prev = d[y - 1] if y > 0 else None
        for x in range(w):
            v = row[x]
            if v == 0.0:
                continue
            if prev is not None:
                v = min(v, prev[x] + 1.0)
                if x > 0:
                    v = min(v, prev[x - 1] + 1.4142)
                if x < w - 1:
                    v = min(v, prev[x + 1] + 1.4142)
            if x > 0:
                v = min(v, row[x - 1] + 1.0)
            row[x] = v
    for y in range(h - 1, -1, -1):
        row = d[y]
        nxt = d[y + 1] if y < h - 1 else None
        for x in range(w - 1, -1, -1):
            v = row[x]
            if v == 0.0:
                continue
            if nxt is not None:
                v = min(v, nxt[x] + 1.0)
                if x > 0:
                    v = min(v, nxt[x - 1] + 1.4142)
                if x < w - 1:
                    v = min(v, nxt[x + 1] + 1.4142)
            if x < w - 1:
                v = min(v, row[x + 1] + 1.0)
            row[x] = v
    return d


def _box3(a: np.ndarray) -> np.ndarray:
    p = np.pad(a, 1, mode="edge")
    h, w = a.shape
    s = np.zeros_like(a)
    for dy in range(3):
        for dx in range(3):
            s += p[dy : dy + h, dx : dx + w]
    return s / 9.0


def _hash_noise(h: int, w: int, seed: float) -> np.ndarray:
    yy, xx = grid(h, w)
    n = (
        np.sin(xx * 12.9898 + yy * 78.233 + seed * 37.719) * 43758.5453
    )
    return n - np.floor(n)


def height_field(mask: np.ndarray, roundness: float = 1.0) -> np.ndarray:
    """Hemispherical height over the mask: 1 on the medial axis, 0 at the rim.

    roundness < 1 flattens the dome (stone slabs), > 1 sharpens it (goo, ghosts).
    """
    d = chamfer(mask)
    dmax = max(d[mask].max(), 1.0)
    t = np.clip(1.0 - d / dmax, 0.0, 1.0)
    t = _box3(t)
    hh = np.clip(1.0 - t * t, 0.0, 1.0) ** (0.5 * roundness)
    return _box3(hh)


def shade(
    mask: np.ndarray,
    cols: list[tuple[int, int, int]],
    light=(-0.55, -0.72, 0.52),
    k: float = 1.0,
    gamma: float = 1.0,
    ao: float = 0.18,
    tex: float = 0.0,
    dither: float = 0.0,
    seed: float = 0.0,
    thresholds: list[float] | None = None,
    roundness: float = 1.0,
    height: np.ndarray | None = None,
    floor: float = 0.0,
    steps: int | None = None,
    auto_steps: bool = True,
) -> tuple[np.ndarray, np.ndarray]:
    """Return (rgb image, intensity field). Only masked pixels are written."""
    h, w = mask.shape
    out = np.zeros((h, w, 3), dtype=np.uint8)
    if not mask.any():
        return out, np.zeros((h, w))

    if auto_steps:
        # Below 40px nothing changes at all — not even a short 5-entry ramp gets
        # padded — so every 32x32 asset stays byte-identical to previous versions.
        if steps is None:
            want = ramp_steps_for((h, w)) if max(h, w) >= 40 else 0
        else:
            want = steps
        if want and want > len(cols):
            cols = expand_ramp(cols, want)

    d = chamfer(mask)
    depth = np.clip(d / max(d[mask].max(), 1.0), 0.0, 1.0)
    hh = height_field(mask, roundness) if height is None else height

    gy, gx = np.gradient(hh)
    # slope scale follows the sprite size so the ramp spans the whole form
    s = 2.6 * k * (max(d[mask].max(), 1.0) / 4.0)
    n = np.stack([-gx * s, -gy * s, np.ones_like(hh)], axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)

    L = np.array(light, dtype=np.float64)
    L /= np.linalg.norm(L)
    inten = np.clip((n * L).sum(-1), 0.0, 1.0)

    # ambient occlusion: rim pixels sit in their own shadow
    inten = inten - (1.0 - depth) * ao
    if tex > 0:
        inten = inten + (_hash_noise(h, w, seed) - 0.5) * tex
    inten = np.clip(inten, 0.0, 1.0) ** gamma
    # ambient floor keeps the shadow side readable instead of collapsing to black
    inten = floor + (1.0 - floor) * inten

    steps = len(cols)
    if thresholds is None:
        thresholds = [i / (steps - 1) for i in range(1, steps)]
    thresholds = list(thresholds)

    idx = np.zeros((h, w), dtype=np.int64)
    for t in thresholds:
        idx += (inten >= t).astype(np.int64)

    if dither > 0:
        # only the last sliver under a threshold gets promoted, on a 4x4 pattern
        yy, xx = grid(h, w)
        thr = BAYER[yy % 4, xx % 4]
        bounds = np.array(thresholds + [1.0])
        lo_t = np.where(idx > 0, bounds[np.clip(idx - 1, 0, steps - 1)], 0.0)
        hi_t = bounds[np.clip(idx, 0, steps - 1)]
        span = np.maximum(hi_t - lo_t, 1e-6)
        frac = (inten - lo_t) / span
        promote = (idx < steps - 1) & (frac > 0.92) & (thr < dither * 0.5)
        idx = np.clip(idx + promote.astype(np.int64), 0, steps - 1)

    cols_arr = np.array(cols, dtype=np.uint8)
    rgb_img = cols_arr[idx]
    out[mask] = rgb_img[mask]
    return out, inten


# ---------------------------------------------------------------- detail stamps


def stamp(
    img: np.ndarray,
    mask: np.ndarray,
    art: list[str],
    palette: dict[str, tuple[int, int, int]],
    x: int,
    y: int,
    overwrite_alpha: bool = True,
) -> None:
    """Paint a small char-grid decal. '.' or ' ' means "leave alone"."""
    h, w = mask.shape
    for r, row in enumerate(art):
        for c, ch in enumerate(row):
            if ch in "._ ":
                continue
            if ch not in palette:
                raise KeyError(f"stamp char {ch!r} missing from palette")
            yy, xx = y + r, x + c
            if 0 <= yy < h and 0 <= xx < w:
                img[yy, xx] = palette[ch]
                if overwrite_alpha:
                    mask[yy, xx] = True


def paint_where(
    img: np.ndarray,
    mask: np.ndarray,
    cond: np.ndarray,
    colour: tuple[int, int, int],
) -> np.ndarray:
    """Recolour pixels that satisfy `cond` (already intersected with mask)."""
    sel = mask & cond
    img[sel] = colour
    return sel


# ---------------------------------------------------------------- composition


def _dilate(m: np.ndarray) -> np.ndarray:
    out = np.zeros_like(m)
    out[1:, :] |= m[:-1, :]
    out[:-1, :] |= m[1:, :]
    out[:, 1:] |= m[:, :-1]
    out[:, :-1] |= m[:, 1:]
    return out


def _dilate_n(m: np.ndarray, n: int) -> np.ndarray:
    out = m.copy()
    for _ in range(max(0, n)):
        out = _dilate(out)
    return out


def add_glow_halo(
    rgba: np.ndarray,
    glow: np.ndarray | None,
    colour: tuple[int, int, int],
    strength: float = 0.7,
    radius: int = 2,
) -> np.ndarray:
    """Scatter dithered glow pixels just outside the outline, near the light.

    ``finish`` blooms RGB but keeps a binary alpha, so a 1x asset's glow never
    survives into an engine that respects alpha. This writes real pixels: a
    sparse Bayer-dithered ring outside the 1px outline, clipped to a couple of
    pixels around the emissive source so the whole silhouette does not glow.
    """
    if glow is None or not glow.any() or strength <= 0:
        return rgba
    h, w = rgba.shape[:2]
    if glow.shape != (h, w):
        # ``finish`` pads the art with the outline margin; line the mask up again
        py, px = h - glow.shape[0], w - glow.shape[1]
        glow = np.pad(glow, ((py // 2, py - py // 2), (px // 2, px - px // 2)))
    solid = rgba[..., 3] > 0
    if not solid.any():
        return rgba

    near = _dilate_n(glow & solid, radius + 1)
    outer = _dilate_n(solid, radius)
    inner = _dilate_n(solid, max(radius - 1, 0))
    ring = outer & ~inner
    halo = ring & near

    yy, xx = grid(h, w)
    threshold = BAYER[yy % 4, xx % 4]
    select = halo & (threshold < min(max(strength, 0.0), 1.0))

    out = rgba.copy()
    out[select, :3] = np.array(colour, dtype=np.uint8)
    out[select, 3] = 255
    return out


def finish(
    img: np.ndarray,
    mask: np.ndarray,
    scale: int = 8,
    outline: tuple[int, int, int] = (18, 12, 24),
    glow: np.ndarray | None = None,
    glow_colour: tuple[int, int, int] = (255, 140, 40),
    glow_strength: float = 0.0,
    glow_radius: float = 5.0,
    art_pad: int = 1,
) -> Image.Image:
    """Add a hard 1px outline, upscale nearest-neighbour, then bloom the glow."""
    h, w = mask.shape
    ph, pw = h + art_pad * 2, w + art_pad * 2

    inner = np.zeros((ph, pw), dtype=bool)
    inner[art_pad : art_pad + h, art_pad : art_pad + w] = mask
    canvas = np.zeros((ph, pw, 3), dtype=np.uint8)
    canvas[art_pad : art_pad + h, art_pad : art_pad + w] = img

    ring = _dilate(inner) & ~inner
    canvas[ring] = np.array(outline, dtype=np.uint8)

    alpha = (inner | ring).astype(np.uint8) * 255
    base = np.dstack([canvas, alpha])

    big = Image.fromarray(base, "RGBA").resize((pw * scale, ph * scale), Image.NEAREST)

    if glow is not None and glow_strength > 0:
        g = np.zeros((ph, pw), dtype=bool)
        g[art_pad : art_pad + h, art_pad : art_pad + w] = glow
        gl = np.zeros((ph, pw, 4), dtype=np.uint8)
        gl[..., 0], gl[..., 1], gl[..., 2] = glow_colour
        gl[..., 3] = np.where(g, 255, 0).astype(np.uint8)
        gl_img = (
            Image.fromarray(gl, "RGBA")
            .resize((pw * scale, ph * scale), Image.NEAREST)
            .filter(ImageFilter.GaussianBlur(glow_radius))
        )
        # additive-ish screen composite: keeps the crisp pixels on top
        bloom = np.asarray(gl_img).astype(np.float32) / 255.0
        bloom[..., 3] *= glow_strength
        src = np.asarray(big).astype(np.float32) / 255.0
        comp = 1.0 - (1.0 - src[..., :3]) * (1.0 - bloom[..., :3] * bloom[..., 3:4])
        out = np.dstack([comp, src[..., 3]])
        big = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGBA")

    return big


def transform(
    img: np.ndarray,
    mask: np.ndarray,
    glow: np.ndarray | None = None,
    sy: float = 1.0,
    sx: float = 1.0,
    dy: int = 0,
    dx: int = 0,
):
    """Nearest-neighbour scale + translate, anchored to the bottom centre.

    This is the single primitive behind every animation frame: an idle breath is
    (sy=0.94, sx=1.03), a hop is dy=-2, a squash-and-lunge is a combination.
    ``dy`` is negative upward.
    """
    h, w = mask.shape
    nh, nw = max(1, round(h * sy)), max(1, round(w * sx))
    a = Image.fromarray(np.dstack([img, (mask * 255).astype(np.uint8)]), "RGBA")
    if (nh, nw) != (h, w):
        a = a.resize((nw, nh), Image.NEAREST)

    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ox = (w - nw) // 2 + dx
    oy = h - nh + dy
    # Clamp so a sprite that already fills the canvas can never be pushed
    # outside it: a downward hurt/attack step on a bottom-heavy creature would
    # otherwise shave its feet off, and an upward bob would decapitate it.
    ox = min(max(ox, 0), w - nw)
    oy = min(max(oy, 0), h - nh)
    canvas.paste(a, (ox, oy), a)
    arr = np.asarray(canvas)
    new_img = arr[..., :3].copy()
    new_mask = arr[..., 3] > 127

    new_glow = None
    if glow is not None:
        g = Image.fromarray((glow.astype(np.uint8) * 255), "L")
        if (nh, nw) != (h, w):
            g = g.resize((nw, nh), Image.NEAREST)
        gc = Image.new("L", (w, h), 0)
        gc.paste(g, (ox, oy))
        new_glow = np.asarray(gc) > 127
    return new_img, new_mask, new_glow


def squash(
    img: np.ndarray,
    mask: np.ndarray,
    sy: float = 0.94,
    sx: float = 1.02,
    glow: np.ndarray | None = None,
):
    """Backwards-compatible alias for a bottom-anchored squash."""
    return transform(img, mask, glow, sy=sy, sx=sx)


# ------------------------------------------------------------------ recolouring


def recolour(img: np.ndarray, table) -> np.ndarray:
    """Swap exact colours according to ``table`` (old rgb -> new rgb).

    Sprites are quantised to palette ramps, so an exact match recolours a whole
    material in one pass while leaving hand-placed accents (glints, gems) alone
    unless they are in the table themselves.
    """
    out = img.copy()
    for old, new in table.items():
        hit = (img[..., 0] == old[0]) & (img[..., 1] == old[1]) & (img[..., 2] == old[2])
        if hit.any():
            out[hit] = new
    return out
