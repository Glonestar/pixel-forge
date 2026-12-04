"""autotile.py — 47-tile blob autotile sets for terrain.

The hard requirement is that two adjacent tiles interlock exactly: where tile A
cuts a corner off, tile B must provide the complementary shape. This module gets
that by *geometry*, not by hand-drawing 47 sprites:

    visible = { p : distance(p, absent sides) > band }
    minus a small quarter-disc at every inner corner

  * an absent side cuts a band along it;
  * two absent sides meeting at a corner produce a rounded convex corner
    automatically, because the distance to the union of the two half-planes
    grows radially there;
  * both sides present but the diagonal absent carves a concave notch, which is
    exactly the "inner corner" tile that separates a 47-set from a 16-set.

Because the shape only depends on which sides are absent, rotational and
reflective equivalents produce identical pixels — so generating all 256 masks
and de-duplicating collapses to the canonical count (~47) with no hand-written
symmetry table to get wrong.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

import decor as decorlib
import pixelforge as pf
import tiles as tl

# bit order, index = bit position. This is the order written into the JSON and
# the order an engine should build the mask in.
BITS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


def _erode(mask: np.ndarray, n: int = 1) -> np.ndarray:
    out = mask.copy()
    for _ in range(n):
        p = np.pad(out, 1, mode="constant", constant_values=False)
        out = (out & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
    return out


def keep_mask(size: int, band: float, r_in: float, bits: dict) -> np.ndarray:
    """Which pixels of this tile belong to the terrain."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    dist = np.full((size, size), np.inf)

    # distance to each absent side; keep only what is farther than `band`
    if not bits["N"]:
        dist = np.minimum(dist, yy + 0.5)
    if not bits["S"]:
        dist = np.minimum(dist, size - yy - 0.5)
    if not bits["W"]:
        dist = np.minimum(dist, xx + 0.5)
    if not bits["E"]:
        dist = np.minimum(dist, size - xx - 0.5)
    keep = dist > band

    # inner corners: both edges present, diagonal absent -> concave notch
    corners = (
        ("N", "E", "NE", size, 0.0),
        ("N", "W", "NW", 0.0, 0.0),
        ("S", "E", "SE", size, float(size)),
        ("S", "W", "SW", 0.0, float(size)),
    )
    for e1, e2, diag, cx, cy in corners:
        if bits[e1] and bits[e2] and not bits[diag]:
            keep &= np.hypot(xx + 0.5 - cx, yy + 0.5 - cy) > r_in
    return keep


def _compose(base: np.ndarray, keep: np.ndarray, rim_colour, rim: bool = True,
             fill: np.ndarray | None = None) -> np.ndarray:
    h, w = base.shape[:2]
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[..., :3] = base
    rgba[..., 3] = np.where(keep, 255, 0)
    if fill is not None:
        # Cut area shows the next terrain down instead of transparency. Because
        # the fill material is one periodic tile repeated at every cell, its
        # phase matches the neighbouring cells pixel for pixel — so the fill
        # runs continuously into them with no seam.
        rgba[~keep, :3] = fill[~keep]
        rgba[~keep, 3] = 255
    if rim:
        edge = keep & ~_erode(keep, 1)
        # A connected side runs to the tile border, so erosion marks the border
        # too. Painting it would draw a grid line between two joined tiles; the
        # real cut edge always sits `band` pixels inside, never on the border.
        edge[0, :] = edge[-1, :] = False
        edge[:, 0] = edge[:, -1] = False
        rgba[edge, :3] = np.array(rim_colour, dtype=np.uint8)
    return rgba


def build_set(name: str, size: int = 32, band: float | None = None,
              r_in: float | None = None, steps: int | None = None,
              rim: bool = True, fill: str | None = None) -> dict:
    """Build a canonical autotile set for a material.

    ``fill`` names the material that shows through this terrain's cut edges.
    Leave it None for a transparent set (a single layer over a background);
    set it to the next terrain down when stacking layers, which closes the gap
    that two independently inset layers would otherwise leave between them.
    """
    band = band if band is not None else max(3.0, size / 6.0)
    r_in = r_in if r_in is not None else max(2.0, band * 0.85)
    base = tl.material(name, size, steps)
    # ramp[0] is near-black; as a 1px cut line it reads as a hard outline rather
    # than a contact shadow. One step up keeps the edge but stays inside the
    # material's own dark range.
    rim_colour = tl.MATERIALS[name]["ramp"][1]
    fill_img = tl.material(fill, size, steps) if fill else None

    tiles, seen, table = [], {}, [0] * 256
    for m in range(256):
        bits = {b: bool(m >> i & 1) for i, b in enumerate(BITS)}
        rgba = _compose(base, keep_mask(size, band, r_in, bits), rim_colour, rim,
                        fill_img)
        key = hashlib_key(rgba)
        if key not in seen:
            seen[key] = len(tiles)
            tiles.append(rgba)
        table[m] = seen[key]
    return {"tiles": tiles, "table": table, "size": size, "band": band,
            "r_in": r_in, "bits": BITS, "name": name,
            "ramp": pf.expand_ramp(tl.MATERIALS[name]["ramp"],
                                   pf.ramp_steps_for((size, size)))}


def hashlib_key(rgba: np.ndarray) -> bytes:
    return rgba.tobytes()


def mask_from_grid(grid: np.ndarray, x: int, y: int, edge_connected: bool = True) -> int:
    """Build the 8-bit index for cell (x, y).

    Out-of-bounds counts as connected by default: a tilemap that fills its grid
    should not grow a cut+rim border along the map edge. Pass
    ``edge_connected=False`` for an isolated shape floating in empty space.
    """
    h, w = grid.shape
    offsets = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]
    m = 0
    for i, (dx, dy) in enumerate(offsets):
        nx, ny = x + dx, y + dy
        if not (0 <= nx < w and 0 <= ny < h):
            if edge_connected:
                m |= 1 << i
            continue
        if grid[ny, nx]:
            m |= 1 << i
    return m


def render_map(grid: np.ndarray, aset: dict, background: str | None = "dirt",
               bg_size: int | None = None, decor: bool = True,
               seed: float = 0.0, decor_scale: float = 1.0) -> Image.Image:
    """Compose a terrain grid using the set — this is the interlock test."""
    h, w = grid.shape
    s = aset["size"]
    out = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    if background:
        bg = tl.material(background, bg_size or s)
        bg_img = Image.fromarray(np.tile(bg, (h, w, 1)).astype(np.uint8), "RGB").convert("RGBA")
        out.alpha_composite(bg_img)

    interior = 255  # all eight neighbours present
    for y in range(h):
        for x in range(w):
            if not grid[y, x]:
                continue
            m = mask_from_grid(grid, x, y)
            idx = aset["table"][m]
            if decor and m == interior and decor_scale > 0:
                # decorate() is deterministic on (x, y, seed) but the *tile* is
                # usually shared, so cache per coordinate is pointless; the
                # stamping itself is a handful of pixels.
                tile_arr = decorlib.decorate(aset["tiles"][idx], aset["name"],
                                             x, y, seed, aset["ramp"], decor_scale)
            else:
                tile_arr = aset["tiles"][idx]
            out.alpha_composite(Image.fromarray(tile_arr, "RGBA"), (x * s, y * s))
    return out


def render_layers(layers, size: int = 32, seed: float = 0.0,
                  decor: bool = True, decor_scale: float = 1.0) -> Image.Image:
    """Stack several terrain layers, bottom first.

    ``layers`` is [(grid, material), ...]. Each layer gets its own autotile set,
    so a grass field over a sand bank over water all cut their own edges.
    """
    if not layers:
        raise ValueError("render_layers needs at least one layer")
    h, w = layers[0][0].shape
    out = Image.new("RGBA", (w * size, h * size), (0, 0, 0, 0))
    prev = None
    top = len(layers) - 1
    for i, (grid, material) in enumerate(layers):
        # the bottom layer fills with itself so the map edge is a clean rectangle
        # rather than a transparent fringe
        #
        # Only the topmost layer gets a rim. Every lower layer's cut edge sits
        # right next to the layer above it, so rimming both produces two parallel
        # dark lines 5px apart along the same shoreline, which reads as a
        # double outline rather than a contact shadow.
        aset = build_set(material, size, fill=prev or material, rim=(i == top))
        layer = render_map(grid, aset, background=None, decor=decor,
                           seed=seed, decor_scale=decor_scale)
        out.alpha_composite(layer)
        prev = material
    return out


LAYER_ORDER = ["water", "sand", "dirt", "stone", "grass"]
CHAR_TO_MATERIAL = {"w": "water", "s": "sand", "d": "dirt", "t": "stone", "g": "grass"}


def parse_ascii(text: str):
    """Turn an ASCII map into ordered layers. '.' or space means empty."""
    rows = [ln.rstrip("\n") for ln in text.splitlines() if ln.strip()]
    if not rows:
        raise ValueError("empty map")
    width = max(len(r) for r in rows)
    rows = [r.ljust(width, ".") for r in rows]
    layers = []
    for material in LAYER_ORDER:
        chars = {ch for ch, mat in CHAR_TO_MATERIAL.items() if mat == material}
        if not chars:
            continue
        grid = np.array([[ch in chars for ch in row] for row in rows], dtype=bool)
        if grid.any():
            layers.append((grid, material))
    return layers, width, len(rows)


def write_autotile(out: Path, names, size: int = 32, demo: bool = True):
    """Write sheet + json per material, plus a composed demo map."""
    adir = out / "autotile"
    adir.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for name in names:
        aset = build_set(name, size)
        tiles = aset["tiles"]
        cols = 8
        rows = (len(tiles) + cols - 1) // cols
        sheet = Image.new("RGBA", (cols * size, rows * size), (0, 0, 0, 0))
        for i, t in enumerate(tiles):
            sheet.alpha_composite(Image.fromarray(t, "RGBA"),
                                  ((i % cols) * size, (i // cols) * size))
        sheet.save(adir / f"{name}_{size}.png")
        sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(
            adir / f"{name}_{size}_4x.png")

        manifest[name] = {
            "tile": [size, size],
            "count": len(tiles),
            "columns": cols,
            "bits": aset["bits"],
            "band": round(aset["band"], 2),
            "inner_corner_radius": round(aset["r_in"], 2),
            "sheet": f"autotile/{name}_{size}.png",
            "table": aset["table"],
        }
        print(f"  autotile {name}: {len(tiles)} canonical tiles from 256 masks "
              f"@ {size}px (band {aset['band']:.1f})")

        if demo:
            g = _demo_grid()
            render_map(g, aset).save(adir / f"{name}_{size}_map.png")

    (out / "autotile.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest


def _demo_grid() -> np.ndarray:
    """A shape with a hole, an island, a straight edge and a staircase."""
    g = np.zeros((10, 14), dtype=bool)
    g[1:9, 1:12] = True          # main mass
    g[3:6, 4:7] = False          # a hole
    g[6:10, 9:13] = True         # a lobe
    g[0, 2:8] = True             # a straight top run
    g[9, 1:3] = True             # a lone ledge
    g[7, 0] = True               # a single disconnected tile
    return g


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Build 47-tile autotile sets.")
    ap.add_argument("--out", default="pixel-art-out")
    ap.add_argument("--tiles", default="all")
    ap.add_argument("--tile-size", type=int, default=32)
    a = ap.parse_args()
    names = list(tl.MATERIALS) if a.tiles in ("all", "*") else a.tiles.split(",")
    write_autotile(Path(a.out), names, a.tile_size)
