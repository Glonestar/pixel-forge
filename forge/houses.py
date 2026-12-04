"""houses.py — Stardew-style cabins: scalloped shingle roofs, log-board walls,
a deep porch, stone chimney, planted windows.

    python -B forge.py --houses --out art

writes art/houses/*.json, one pixelbolt recipe per variant.

Symbols are one character per pixel:
  boards 1/2/3, roof 4/5/6/7, trim T/t/u, stone m/M/n, door o/O,
  glass g/G, lamp l, flowers b/y, white W, outline k.
"""
from __future__ import annotations

import json
from pathlib import Path

SCHEMES = {
    #        wall l/m/d              roof l/m/d/ridge
    "cabin":   ("#d29a5c", "#b87a3e", "#8f5a2a", "#d4533c", "#b03c2a", "#8a2f22", "#f07a5e"),
    "plaster": ("#f2e6c8", "#e2d0a8", "#c2ad84", "#d4533c", "#b03c2a", "#8a2f22", "#f07a5e"),
    "blue":    ("#f2e6c8", "#e2d0a8", "#c2ad84", "#6b86a8", "#526d8c", "#3b4f66", "#93b0cc"),
    "green":   ("#dccfa8", "#c8b88c", "#a5946a", "#6f9163", "#557a4c", "#3f5c39", "#93b585"),
    "orange":  ("#f0d8b0", "#dcc08e", "#bda072", "#e08a3c", "#c06f2a", "#96501c", "#f5ab60"),
}


def palette(scheme: str) -> dict:
    w1, w2, w3, r1, r2, r3, r4 = SCHEMES[scheme]
    return {
        "k": "#2a1a12",
        "1": w1, "2": w2, "3": w3,
        "4": r1, "5": r2, "6": r3, "7": r4,
        "T": "#6b4423", "t": "#8f6231", "u": "#402a16",
        "m": "#8d8a84", "M": "#b8b4ac", "n": "#5f5c58",
        "o": "#8a5a2e", "O": "#a8743c",
        "l": "#ffd97a", "g": "#9fd0e2", "G": "#e2f4fb",
        "b": "#cf4550", "y": "#f2cd6a", "W": "#fbf7ee",
    }


def _grid(w, h):
    return [["."] * w for _ in range(h)]


def _put(g, x, y, c):
    if 0 <= y < len(g) and 0 <= x < len(g[0]):
        g[y][x] = c


def _box(g, x1, y1, x2, y2, c):
    for y in range(y1, y2 + 1):
        for x in range(x1, x2 + 1):
            _put(g, x, y, c)


def _outline(g, k="k"):
    h, w = len(g), len(g[0])
    src = [r[:] for r in g]
    for y in range(h):
        for x in range(w):
            if src[y][x] != ".":
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and src[ny][nx] != ".":
                    g[y][x] = k
                    break


def house(W=58, wall_h=40, roof_h=38, logs=True, chimney=0.68, planter=True):
    """One cabin. The last rows of the grid are the ground line."""
    H = roof_h + wall_h + 16
    g = _grid(W + 10, H)
    ox = 5
    cx = ox + W / 2

    wall_top = roof_h
    wall_bot = H - 14
    deck_y = H - 10

    # ---------------------------------------------------------------- boards
    _box(g, ox, wall_top, ox + W - 1, wall_bot, "2")
    step = 5 if logs else 4
    for y in range(wall_top, wall_bot + 1):
        r = (y - wall_top) % step
        if r == 0:
            _box(g, ox, y, ox + W - 1, y, "3")
        elif r == 1:
            _box(g, ox, y, ox + W - 1, y, "1")
    if not logs:                                  # plaster: light stipple
        for y in range(wall_top + 1, wall_bot):
            for x in range(ox, ox + W):
                if (x * 5 + y * 3) % 37 == 0:
                    _put(g, x, y, "3")
    _box(g, ox, wall_top, ox + 1, wall_bot, "T")
    _box(g, ox + W - 2, wall_top, ox + W - 1, wall_bot, "T")

    # ------------------------------------------------------------ stone base
    _box(g, ox, wall_bot - 3, ox + W - 1, wall_bot, "m")
    for x in range(ox, ox + W):
        if (x - ox) % 6 == 0:
            for y in range(wall_bot - 2, wall_bot + 1):
                _put(g, x, y, "n")
        if (x - ox) % 6 == 3:
            _put(g, x, wall_bot - 3, "M")

    # ------------------------------------------------------------------ porch
    _box(g, ox - 3, deck_y, ox + W + 2, deck_y + 2, "t")
    for x in range(ox - 3, ox + W + 3, 3):
        _put(g, x, deck_y + 1, "T")
    _box(g, ox - 3, deck_y + 3, ox + W + 2, deck_y + 3, "u")
    for px in (ox - 1, ox + W):
        _box(g, px, wall_top + 6, px + 1, deck_y - 1, "T")
        _put(g, px, wall_top + 6, "t")
    _box(g, ox - 1, deck_y - 3, ox + 1, deck_y - 2, "T")     # rail ends
    _box(g, ox + W - 1, deck_y - 3, ox + W, deck_y - 2, "T")
    _box(g, int(cx) - 7, deck_y + 4, int(cx) + 7, deck_y + 5, "t")

    # ------------------------------------------------------------------- door
    dw, dh = 14, 24
    dx = int(cx) - dw // 2
    dy = deck_y - dh - 1
    _box(g, dx - 2, dy - 2, dx + dw + 1, deck_y, "u")
    _box(g, dx - 1, dy - 1, dx + dw, deck_y - 1, "o")
    for x in range(dx + 3, dx + dw, 4):
        for y in range(dy + 1, deck_y - 1):
            _put(g, x, y, "O")
    _box(g, dx + 3, dy + 2, dx + dw - 4, dy + 6, "W")
    _box(g, dx + 4, dy + 3, dx + dw - 5, dy + 5, "g")
    _put(g, dx + dw - 3, dy + 13, "l")

    # ---------------------------------------------------------------- window
    ww, wh = 16, 13
    wx = ox + 6
    wy = wall_top + 9
    _box(g, wx - 2, wy - 2, wx + ww + 1, wy + wh + 1, "T")
    _box(g, wx - 1, wy - 1, wx + ww, wy + wh, "W")
    _box(g, wx, wy, wx + ww - 1, wy + wh - 1, "g")
    for i in range(2, ww - 1, 5):
        _box(g, wx + i, wy, wx + i, wy + wh - 1, "W")
    for j in range(4, wh - 1, 5):
        _box(g, wx, wy + j, wx + ww - 1, wy + j, "W")
    _box(g, wx + 1, wy + 1, wx + 3, wy + 2, "G")
    if planter:
        _box(g, wx - 2, wy + wh + 2, wx + ww + 1, wy + wh + 4, "t")
        _box(g, wx - 2, wy + wh + 2, wx + ww + 1, wy + wh + 2, "T")
        for fx in range(wx - 1, wx + ww):
            _put(g, fx, wy + wh + 1, "b" if fx % 3 else "y")

    # ------------------------------------------------------------------- roof
    eave = W / 2 + 5
    ridge = 3.0
    for y in range(0, roof_h + 1):
        t = y / roof_h
        half = ridge + (eave - ridge) * t
        x1, x2 = int(round(cx - half)), int(round(cx + half))
        row = y // 4
        for x in range(max(0, x1), min(len(g[0]) - 1, x2) + 1):
            if y % 4 == 3:
                c = "6"                      # shadow under every shingle row
            elif (x + row * 4) % 8 == 0:
                c = "6"                      # staggered seam
            else:
                c = "7" if (x - x1) < (x2 - x1) * 0.35 else "4"
            _put(g, x, y, c)
    # scalloped bottom edge of each row along the slopes
    for y in range(0, roof_h + 1):
        t = y / roof_h
        half = ridge + (eave - ridge) * t
        for x in (int(round(cx - half)), int(round(cx + half))):
            _put(g, x, y, "6")
    _box(g, int(cx) - 4, 0, int(cx) + 4, 1, "7")
    _box(g, int(cx) - 4, 2, int(cx) + 4, 2, "6")
    # eave board + shadow on the wall
    _box(g, int(cx - eave), roof_h, int(cx + eave), roof_h, "u")
    _box(g, ox, roof_h + 1, ox + W - 1, roof_h + 1, "2")

    # dormer
    gx, gy = int(cx) - 5, roof_h - 22
    _box(g, gx - 1, gy - 4, gx + 7, gy + 6, "u")
    _box(g, gx, gy - 3, gx + 6, gy + 5, "1")
    _box(g, gx + 1, gy - 1, gx + 5, gy + 4, "g")
    _box(g, gx + 3, gy - 1, gx + 3, gy + 4, "W")
    _put(g, gx + 2, gy, "G")
    _box(g, gx - 2, gy - 5, gx + 8, gy - 5, "6")

    # ---------------------------------------------------------------- chimney
    if chimney is not None:
        chx = int(ox + W * chimney)
        t = (abs(chx - cx) - ridge) / max(1.0, eave - ridge)
        surf = int(round(t * roof_h))
        top = max(1, surf - 12)
        _box(g, chx - 4, top, chx + 4, surf + 2, "m")
        for y in range(top, surf + 3, 3):
            _box(g, chx - 4, y, chx + 4, y, "n")
        for y in (top + 1, top + 4, top + 7):
            for x in (chx - 2, chx + 2):
                _put(g, x, y, "M")
        _box(g, chx - 5, top - 2, chx + 5, top - 1, "M")

    _outline(g)
    return g


VARIANTS = [
    dict(name="h01_cabin", W=58, wall_h=40, roof_h=38, scheme="cabin", logs=True),
    dict(name="h02_plaster", W=54, wall_h=38, roof_h=36, scheme="plaster", logs=False),
    dict(name="h03_blue", W=56, wall_h=40, roof_h=38, scheme="blue", logs=False),
    dict(name="h04_green", W=50, wall_h=36, roof_h=34, scheme="green", logs=True),
    dict(name="h05_orange", W=52, wall_h=38, roof_h=36, scheme="orange", logs=False),
    dict(name="h06_small", W=44, wall_h=32, roof_h=30, scheme="cabin", logs=True),
]


def write_houses(out: Path) -> list[str]:
    hdir = Path(out) / "houses"
    hdir.mkdir(parents=True, exist_ok=True)
    names = []
    for v in VARIANTS:
        g = house(W=v["W"], wall_h=v["wall_h"], roof_h=v["roof_h"],
                  logs=v.get("logs", True))
        rows = ["".join(r) for r in g]
        spec = {
            "version": 1, "name": v["name"],
            "width": len(rows[0]), "height": len(rows),
            "palette": palette(v["scheme"]),
            "symbols": {"art": rows},
            "frames": [{"name": "idle", "duration": 100,
                        "layers": [{"name": "art",
                                    "ops": [{"op": "stamp", "symbol": "art", "x": 0, "y": 0}]}]}],
            "sheet": {"columns": 1},
        }
        (hdir / f"{v['name']}.json").write_text(
            json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
        names.append(v["name"])
    return names
