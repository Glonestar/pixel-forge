"""props.py 閳?top-down props authored as pixelbolt recipes (symbol grids).

Every prop is a plain JSON recipe: a palette, one character grid, and one frame
that stamps it. That keeps props editable with pixel_patch, re-colourable by
swapping the palette, and composable in a scene by path (`{"recipe": "..."}`).

    python -B forge.py --props --out art

writes art/props/{pine,oak,cottage,boulder,bush,inn,detail}.json.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

# ------------------------------------------------------------------ helpers


def _grid(w: int, h: int):
    return [["."] * w for _ in range(h)]


def _put(g, x, y, c):
    if 0 <= y < len(g) and 0 <= x < len(g[0]):
        g[y][x] = c


def _box(g, x1, y1, x2, y2, c):
    for y in range(y1, y2 + 1):
        for x in range(x1, x2 + 1):
            _put(g, x, y, c)


def _outline(g, k="k"):
    """1px silhouette outline in the prop's own dark key."""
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


def _hash(x: int, y: int, seed: int = 0) -> float:
    n = (x * 374761393 + y * 668265263 + seed * 1442695040) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65536.0


def _recipe(name: str, g, palette: dict) -> dict:
    rows = ["".join(r) for r in g]
    return {
        "version": 1,
        "name": name,
        "width": len(g[0]),
        "height": len(g),
        "palette": palette,
        "symbols": {"art": rows},
        "frames": [{"name": "idle", "duration": 100,
                    "layers": [{"name": "art",
                                "ops": [{"op": "stamp", "symbol": "art", "x": 0, "y": 0}]}]}],
        "sheet": {"columns": 1},
    }


# -------------------------------------------------------------------- trees


def pine():
    """22x38 conifer: four ragged skirts, lit from the upper left."""
    W, H = 22, 38
    g = _grid(W, H)
    cx = 10
    for y in range(26, H):
        for x in (cx, cx + 1):
            g[y][x] = "t" if x == cx else "u"
    for y in (36, 37):
        for x in (cx - 2, cx - 1, cx + 2, cx + 3):
            g[y][x] = "u"
    for ti, (y0, y1, h0, h1) in enumerate([(2, 12, 1, 6), (9, 19, 2, 8),
                                           (16, 26, 4, 10), (22, 31, 6, 11)]):
        for y in range(y0, y1 + 1):
            t = (y - y0) / max(1, y1 - y0)
            half = int(round(h0 + (h1 - h0) * t))
            x1, x2 = cx - half, cx + half + 1
            span = max(1, x2 - x1)
            for x in range(x1, x2 + 1):
                if not (0 <= x < W):
                    continue
                f = (x - x1) / span
                if y == y1:
                    g[y][x] = "d"
                elif y == y0:
                    g[y][x] = "l"
                elif f < 0.3:
                    g[y][x] = "l"
                elif f < 0.68:
                    g[y][x] = "m"
                else:
                    g[y][x] = "d"
            for x in (x1, x2):
                if 0 <= x < W and y == y1 - 1 and y + 1 < H:
                    g[y + 1][x] = "d"
        for y in range(y0 + 1, y1):
            for x in range(cx - 12, cx + 13):
                if 0 <= x < W and g[y][x] == "m" and _hash(x, y, ti + 7) < 0.07:
                    g[y][x] = "l"
    for y in range(0, 3):
        g[y][cx] = "l"
        g[y][cx + 1] = "d"
    _outline(g)
    return g


def oak():
    """30x36 broadleaf: lobed crown, radial light, a few gaps."""
    W, H = 30, 36
    g = _grid(W, H)
    cx, cy = 14, 12
    for y in range(22, H):
        wide = 2 if y < 30 else 3
        for x in range(cx - wide, cx + wide + 1):
            g[y][x] = "t" if x < cx else ("T" if x == cx else "u")
    for y in range(34, H):
        for x in (cx - 7, cx - 6, cx + 6, cx + 7):
            g[y][x] = "u"
    for y in (33, 34):
        for x in (cx - 4, cx + 4):
            g[y][x] = "u"
    crown = set()
    for lx, ly, r in [(9, 10, 8), (19, 10, 8), (14, 5, 7), (5, 15, 6), (23, 15, 6), (14, 14, 7)]:
        for y in range(max(0, ly - r - 1), min(H, ly + r + 2)):
            for x in range(max(0, lx - r - 1), min(W, lx + r + 2)):
                dx, dy = x - lx, y - ly
                d = (dx * dx + dy * dy) ** 0.5
                ang = math.atan2(dy, dx)
                wob = 1.0 + 0.13 * math.sin(3.3 * ang + lx * 0.7) + 0.07 * math.sin(6.1 * ang + ly)
                if d <= r * wob:
                    crown.add((x, y))
    lx0, ly0, far = cx - 7, cy - 10, 16.0
    for x, y in crown:
        d = (((x - lx0) ** 2 + (y - ly0) ** 2) ** 0.5) / far
        g[y][x] = ("L" if d < 0.52 else "l" if d < 0.74 else "m" if d < 0.94
                   else "d" if d < 1.1 else "D")
    for x, y in [(6, 7), (7, 7), (7, 8), (11, 3), (12, 3), (4, 13), (17, 4)]:
        if (x, y) in crown:
            g[y][x] = "L"
    for x, y in [(21, 16), (22, 17), (18, 19), (10, 19), (25, 12), (5, 17)]:
        if (x, y) in crown:
            g[y][x] = "D"
    for x, y in [(13, 11), (20, 8), (8, 16)]:
        if (x, y) in crown:
            g[y][x] = "."
    _outline(g)
    return g


def bush():
    """18x15 shrub with berries."""
    W, H = 18, 15
    g = _grid(W, H)
    crown = set()
    for lx, ly, r in [(6, 8, 5), (12, 8, 5), (9, 4, 4)]:
        for y in range(max(0, ly - r), min(H, ly + r + 1)):
            for x in range(max(0, lx - r), min(W, lx + r + 1)):
                if (x - lx) ** 2 + (y - ly) ** 2 <= r * r:
                    crown.add((x, y))
    for x, y in crown:
        v = ((x - 9) * 0.55 + (y - 7) * 0.75) / 5.5 + 0.5
        g[y][x] = "L" if v < 0.24 else ("l" if v < 0.58 else "d")
    for x, y in [(5, 8), (12, 7), (9, 9)]:
        if (x, y) in crown:
            g[y][x] = "b"
    _outline(g)
    return g


def boulder():
    """20x15 faceted rock with a moss patch."""
    W, H = 20, 15
    g = _grid(W, H)
    for y in range(2, 13):
        half = 7 - abs(y - 8) // 2
        for x in range(10 - half, 10 + half):
            f = ((x - 10) * 0.7 + (y - 8) * 0.6) / 8.0 + 0.5
            g[y][x] = "L" if f < 0.22 else ("l" if f < 0.46 else ("m" if f < 0.74 else "d"))
    for x, y in [(6, 9), (7, 9), (8, 10), (6, 10), (7, 11)]:
        g[y][x] = "d"
    for x, y in [(12, 5), (13, 5), (13, 6)]:
        g[y][x] = "L"
    for x, y in [(3, 5), (4, 5), (3, 6)]:
        g[y][x] = "g"
    _outline(g)
    return g


# ---------------------------------------------------------------- buildings


def cottage():
    """34x30 red-roofed cottage."""
    W, H = 34, 30
    g = _grid(W, H)
    for y in range(2, 17):
        half = 3 + (y - 2)
        for x in range(17 - half, 17 + half):
            band = (y - 2) % 4
            g[y][x] = ("R" if y < 4 else "r" if band == 3 else ("q" if x < 17 else "Q"))
    for x in range(4, 31):
        g[16][x] = "e"
    _box(g, 5, 17, 30, 27, "w")
    for x in range(5, 31):
        g[27][x] = "s"
        g[28][x] = "s"
    for y in range(17, 27):
        g[y][5] = g[y][30] = "b"
    for x in range(5, 31):
        g[17][x] = "b"
    for y in range(22, 28):
        for x in range(15, 20):
            g[y][x] = "n" if x == 15 else "o"
    g[22][15] = g[22][19] = "z"
    for wy in (19, 20):
        for wx in (8, 9, 10, 24, 25, 26):
            g[wy][wx] = "c"
    for wx in (7, 11, 23, 27):
        g[19][wx] = g[20][wx] = "b"
    for y in range(0, 7):                                   # chimney near the ridge
        for x in range(18, 22):
            g[y][x] = "m" if x < 21 else "d"
    for x in range(18, 22):
        g[0][x] = "s"
    _outline(g)
    return g


def inn():
    """64x76 two-storey inn: tiled roof, attic window, timber walls, lantern."""
    W, H = 64, 76
    g = _grid(W, H)

    for row in range(2):                                    # stone foundation
        y0 = 68 + row * 4
        offset = 0 if row % 2 == 0 else 5
        for y in range(y0, y0 + 4):
            for x in range(4, 60):
                g[y][x] = "n" if ((x + offset) % 11 == 0 or y == y0 + 3) else (
                    "M" if (x + y) % 7 else "m")
    _box(g, 4, 67, 59, 67, "S")

    _box(g, 6, 50, 57, 66, "w")                             # ground storey
    _box(g, 6, 50, 57, 50, "u")
    _box(g, 6, 51, 57, 51, "s")
    _box(g, 6, 66, 57, 66, "S")
    for x in (6, 7, 56, 57):
        _box(g, x, 50, x, 66, "u")
    _box(g, 30, 51, 31, 66, "u")
    _box(g, 6, 58, 57, 58, "u")
    for x in range(9, 55):
        if (x * 7) % 13 == 0:
            g[54][x] = "s"
            g[62][x] = "s"

    _box(g, 25, 51, 38, 68, "k")                            # door
    _box(g, 26, 52, 37, 67, "o")
    for x in range(27, 37, 3):
        _box(g, x, 53, x, 66, "O")
    _box(g, 26, 57, 37, 57, "i")
    _box(g, 26, 63, 37, 63, "i")
    for py in (53, 59):
        _box(g, 28, py, 34, py + 3, "O")
        _box(g, 29, py + 1, 33, py + 2, "o")
    g[60][35] = g[60][36] = "l"
    _box(g, 24, 68, 39, 68, "m")
    _box(g, 24, 69, 39, 69, "n")

    for wx in (9, 41):                                      # ground windows
        _box(g, wx, 52, wx + 10, 65, "u")
        _box(g, wx + 1, 53, wx + 9, 64, "g")
        _box(g, wx + 5, 53, wx + 5, 64, "u")
        _box(g, wx + 1, 58, wx + 9, 58, "u")
        g[54][wx + 2] = g[54][wx + 3] = g[55][wx + 2] = "G"
        for cy in (54, 55, 56, 59, 60):
            g[cy][wx + 9] = "c"
            g[cy][wx + 1] = "c"
        _box(g, wx - 1, 64, wx + 11, 64, "M")
        _box(g, wx, 65, wx + 10, 66, "u")
        for fx in range(wx + 1, wx + 10):
            g[65][fx] = "f" if fx % 2 else "F"
        _box(g, wx - 1, 66, wx + 11, 66, "k")

    _box(g, 21, 54, 22, 54, "i")                            # lantern
    _box(g, 20, 55, 23, 55, "i")
    _box(g, 20, 56, 23, 59, "i")
    g[57][21] = "l"
    g[57][22] = "h"
    g[58][21] = g[58][22] = "l"
    _box(g, 20, 59, 23, 59, "i")
    g[60][21] = "y"

    _box(g, 3, 48, 60, 49, "u")                             # jetty
    _box(g, 3, 49, 60, 49, "k")

    _box(g, 8, 30, 55, 47, "w")                             # upper storey
    _box(g, 8, 30, 55, 31, "S")
    for x in (8, 9, 54, 55):
        _box(g, x, 30, x, 47, "u")
    _box(g, 8, 38, 55, 38, "u")
    for x in range(12, 52):
        if (x * 5) % 11 == 0:
            g[34][x] = "s"
            g[44][x] = "s"
    for wx in (12, 27, 42):
        _box(g, wx, 32, wx + 9, 43, "u")
        _box(g, wx + 1, 33, wx + 8, 42, "g")
        _box(g, wx + 4, 33, wx + 4, 42, "u")
        _box(g, wx + 1, 37, wx + 8, 37, "u")
        g[34][wx + 2] = g[34][wx + 3] = g[35][wx + 2] = "G"
        _box(g, wx + 1, 33, wx + 8, 33, "c")
        for cy in (35, 36, 38, 39, 40):
            g[cy][wx + 8] = "c"
            g[cy][wx + 1] = "c"
        _box(g, wx - 1, 43, wx + 10, 43, "M")

    RIDGE_Y, EAVE_Y = 10, 30                                # roof
    for y in range(RIDGE_Y, EAVE_Y + 1):
        half = int(13 + (y - RIDGE_Y) * 17 / (EAVE_Y - RIDGE_Y))
        x1, x2 = 32 - half, 31 + half
        dark = y >= EAVE_Y - 5
        for x in range(max(0, x1), min(W - 1, x2) + 1):
            t = (y - RIDGE_Y) % 4
            grout = ((x - RIDGE_Y) + 4 * ((y - RIDGE_Y) // 4)) % 8 == 0
            if grout or t == 0:
                g[y][x] = "Q" if dark else "q"
            elif t == 1:
                g[y][x] = "r" if dark else "R"
            else:
                g[y][x] = "q" if dark else "r"
    _box(g, 20, 8, 43, 9, "Q")
    _box(g, 20, 8, 43, 8, "q")
    _box(g, 22, 7, 41, 7, "Q")
    _box(g, 27, 17, 37, 27, "u")                            # attic window
    _box(g, 28, 18, 36, 26, "g")
    _box(g, 31, 18, 31, 26, "u")
    _box(g, 28, 21, 36, 21, "u")
    g[19][29] = g[19][30] = g[20][29] = "G"
    _box(g, 26, 27, 38, 27, "M")
    for x, y in [(11, 27), (12, 27), (12, 28), (13, 28), (14, 29), (26, 28), (27, 29)]:
        g[y][x] = "F"
    for x, y in [(22, 19), (23, 19), (31, 25), (44, 16), (45, 16), (45, 17)]:
        g[y][x] = "q"
    for x, y in [(13, 25), (14, 25), (38, 19), (39, 20)]:
        g[y][x] = "R"
    _box(g, 2, 30, 61, 30, "T")
    _box(g, 2, 31, 61, 31, "u")

    _box(g, 43, 1, 51, 13, "k")                             # chimney
    _box(g, 44, 2, 50, 12, "b")
    for y in range(3, 12, 3):
        _box(g, 44, y, 50, y, "k")
    for x in (44, 47, 50):
        _box(g, x, 2, x, 12, "B")
    _box(g, 42, 0, 52, 1, "n")
    _box(g, 42, 0, 52, 0, "M")

    _outline(g)
    return g


# ----------------------------------------------------------------- scatter


def _detail_frames():
    """Six 16x16 motifs stamped over grass and water cells."""
    T = 16

    def blank():
        return [["."] * T for _ in range(T)]

    def flowers():
        g = blank()
        for cx, cy, pet in ((5, 10, "y"), (10, 12, "p"), (7, 13, "w")):
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                _put(g, cx + dx, cy + dy, pet)
            _put(g, cx, cy, "w")
            _put(g, cx, cy + 1, "d")
            _put(g, cx, cy + 2, "G")
        return g

    def tuft():
        g = blank()
        for x, top in ((4, 9), (6, 7), (8, 8), (10, 6), (12, 10)):
            for y in range(top, 15):
                _put(g, x, y, "G" if y < top + 2 else "d")
            _put(g, x + (1 if x % 3 else -1), top - 1, "G")
        return g

    def pebbles():
        g = blank()
        for x, y in ((4, 12), (7, 13), (10, 11)):
            _put(g, x, y, "m")
            _put(g, x + 1, y, "M")
            _put(g, x, y + 1, "M")
        return g

    def mushroom():
        g = blank()
        for x in range(6, 11):
            _put(g, x, 9, "r")
            _put(g, x, 10, "r")
        for x in (7, 9):
            _put(g, x, 9, "w")
        for x in range(7, 10):
            _put(g, x, 11, "w")
        for y in range(12, 15):
            _put(g, 8, y, "B")
        return g

    def ripple():
        g = blank()
        for x in range(4, 8):
            _put(g, x, 7, "c")
        for x in range(9, 13):
            _put(g, x, 10, "C")
        for x in range(5, 8):
            _put(g, x, 12, "c")
        return g

    def sparkle():
        g = blank()
        for x, y in ((5, 6), (10, 9), (7, 12)):
            _put(g, x, y, "C")
            _put(g, x + 1, y, "c")
        return g

    def foam():
        g = blank()
        for x in range(4, 12):
            _put(g, x, 4, "c")
        for x in (5, 8, 10):
            _put(g, x, 3, "c")
        for x in range(6, 10):
            _put(g, x, 5, "c")
        return g

    def cracks():
        g = blank()
        for x, y in [(4, 6), (5, 7), (5, 8), (6, 8), (6, 9), (7, 9), (8, 10), (9, 11)]:
            _put(g, x, y, "M")
        for x, y in [(10, 5), (11, 6), (11, 7)]:
            _put(g, x, y, "M")
        return g

    def dash_h():
        g = blank()
        for x in range(2, 14):
            _put(g, x, 7, "C")
            _put(g, x, 8, "c")
        return g

    def dash_v():
        g = blank()
        for y in range(2, 14):
            _put(g, 7, y, "C")
            _put(g, 8, y, "c")
        return g

    def crosswalk():
        g = blank()
        for x in range(2, 14, 3):
            for y in range(3, 13):
                _put(g, x, y, "C")
        return g

    frames = {"flowers": flowers(), "tuft": tuft(), "pebbles": pebbles(),
              "mushroom": mushroom(), "ripple": ripple(), "sparkle": sparkle(),
              "foam": foam(), "cracks": cracks(), "dash-h": dash_h(),
              "dash-v": dash_v(), "crosswalk": crosswalk()}
    pal = {"k": "#241a12", "w": "#f6f0dd", "y": "#e8c46a", "r": "#c9434a",
           "p": "#e08fa0", "g": "#4f8a3f", "G": "#67a447", "d": "#2f5a24",
           "m": "#8b9198", "M": "#5d626a", "b": "#8a6238", "B": "#c2a06a",
           "c": "#cfe8f2", "C": "#eaf7ff", "W": "#3a78bb"}
    spec = {
        "version": 1, "name": "detail", "width": T, "height": T,
        "palette": pal,
        "symbols": {n: ["".join(r) for r in g] for n, g in frames.items()},
        "frames": [{"name": n, "duration": 100,
                    "layers": [{"name": n, "ops": [{"op": "stamp", "symbol": n, "x": 0, "y": 0}]}]}
                   for n in frames],
        "sheet": {"columns": 11},
    }
    return spec


# ------------------------------------------------------------------- city


def _facade(W, H, floors, pal, awning=False, balcony=False, antenna=False,
            shopfront=True, glass_style=False):
    """A city building: parapet, floor bands, window grid, ground floor."""
    g = _grid(W, H)
    _box(g, 0, 5, W - 1, H - 1, "w")
    _box(g, 0, 3, W - 1, 5, "r")                       # parapet
    _box(g, 0, 6, W - 1, 6, "R")
    _box(g, 0, H - 1, W - 1, H - 1, "R")               # base shade
    if antenna:
        for y in range(0, 4):
            g[y][W // 2] = "k"
        g[0][W // 2 - 1] = g[0][W // 2 + 1] = "k"
    top = 8
    bottom = H - (18 if shopfront else 6)
    step = max(9, (bottom - top) // max(1, floors))
    for f in range(floors):
        y = top + f * step
        if y + step - 2 >= bottom:
            break
        _box(g, 1, y + step - 3, W - 2, y + step - 3, "b")     # floor band
        cols = 3 if W >= 38 else 2
        cell = (W - 4) // cols
        for c in range(cols):
            x = 2 + c * cell + (cell - 9) // 2
            _box(g, x, y, x + 8, y + step - 6, "b")
            _box(g, x + 1, y + 1, x + 7, y + step - 7, "g" if not glass_style else "G")
            _box(g, x + 4, y + 1, x + 4, y + step - 7, "b")
            if not glass_style:
                _put(g, x + 2, y + 2, "G")
            if balcony and f < floors - 1:
                _box(g, x - 1, y + step - 5, x + 9, y + step - 5, "k")
    if shopfront:
        y0 = H - 16
        _box(g, 2, y0, W - 3, H - 2, "g")                      # shop glazing
        _box(g, 2, y0, W - 3, y0, "b")
        door = W // 2 - 4
        _box(g, door, H - 13, door + 8, H - 2, "b")
        _box(g, door + 1, H - 12, door + 7, H - 2, "d")
        for x in range(4, W - 4, 6):
            _box(g, x, y0 + 1, x, H - 3, "b")
        if awning:
            for x in range(1, W - 1):
                g[y0 - 2][x] = "a" if (x // 3) % 2 else "A"
            _box(g, 1, y0 - 1, W - 2, y0 - 1, "k")
    return g


def shop():
    """40x44 two-storey shop with a striped awning."""
    return _facade(40, 44, 2, None, awning=True)


def brownstone():
    """28x58 narrow brick walk-up with balconies."""
    return _facade(28, 58, 3, None, balcony=True)


def apartment():
    """44x86 concrete apartment block."""
    return _facade(44, 86, 5, None, balcony=True)


def office():
    """46x112 glass office tower."""
    return _facade(46, 112, 7, None, glass_style=True)


def tower_hi():
    """38x136 slim tower with an antenna."""
    return _facade(38, 136, 9, None, glass_style=True, antenna=True)


def cafe():
    """36x30 single-storey cafe with awning and tables."""
    W, H = 36, 30
    g = _grid(W, H)
    _box(g, 1, 6, W - 2, H - 2, "w")
    _box(g, 0, 3, W - 1, 6, "r")
    _box(g, 0, 7, W - 1, 7, "R")
    _box(g, 3, 12, W - 4, H - 3, "g")
    _box(g, 3, 12, W - 4, 12, "b")
    for x in range(6, W - 4, 7):
        _box(g, x, 13, x, H - 4, "b")
    for x in range(1, W - 1):
        g[10][x] = "a" if (x // 3) % 2 else "A"
    _box(g, 1, 11, W - 2, 11, "k")
    _box(g, 14, 20, 21, H - 2, "b")
    _box(g, 15, 21, 20, H - 2, "d")
    return g


def lamp():
    """8x30 street lamp."""
    W, H = 8, 30
    g = _grid(W, H)
    for y in range(6, H):
        g[y][3] = "k"
        g[y][4] = "K"
    _box(g, 2, 0, 5, 4, "k")
    _box(g, 3, 1, 4, 3, "l")
    _box(g, 1, 29, 6, 29, "k")
    return g


def car():
    """24x14 car, side view."""
    W, H = 24, 14
    g = _grid(W, H)
    _box(g, 1, 6, W - 2, 11, "c")
    _box(g, 4, 3, W - 5, 6, "c")
    _box(g, 5, 4, W - 6, 5, "G")
    _box(g, 1, 10, W - 2, 11, "K")
    for x in (4, W - 7):
        _box(g, x, 8, x + 3, 12, "k")
        _box(g, x + 1, 9, x + 2, 11, "K")
    _box(g, W - 4, 7, W - 3, 8, "y")
    return g


def planter():
    """16x20 street tree in a planter box."""
    W, H = 16, 20
    g = _grid(W, H)
    _box(g, 2, 13, 13, 18, "k")
    _box(g, 3, 14, 12, 18, "d")
    _box(g, 4, 18, 11, 18, "K")
    for y in range(6, 14):
        g[y][7] = g[y][8] = "t"
    for y in range(2, 10):
        half = 5 - abs(y - 6)
        for x in range(8 - half, 8 + half):
            g[y][x] = "L" if x < 8 else "l"
    _outline(g)
    return g

# --------------------------------------------------------------- new scenes


def palm():
    """20x30 palm: curved ringed trunk, six drooping fronds, two coconuts."""
    W, H = 20, 30
    g = _grid(W, H)
    for y in range(13, 30):
        t = (29 - y) / 16.0
        x = 9 + int(round(2.4 * t))
        g[y][x] = "t"
        g[y][x + 1] = "u"
        if y % 3 == 0:
            g[y][x] = "u"
            g[y][x + 1] = "k"
    cx, cy = 11, 12
    fronds = [(1, 0.35), (0.75, 0.75), (0.2, 1.0), (-0.2, 1.0), (-0.75, 0.75), (-1, 0.35)]
    for dx, dy in fronds:
        for step in range(1, 9):
            x = int(round(cx + dx * step))
            y = int(round(cy + dy * step * 0.55 + (step * step) * 0.06))
            _put(g, x, y, "l" if step < 6 else "L")
            _put(g, x + (1 if dx >= 0 else -1), y + 1, "d")
    for x, y in [(10, 13), (12, 13), (11, 14)]:
        g[y][x] = "c"
    _outline(g)
    return g


def spire():
    """18x36 rock spire with a snow cap."""
    W, H = 18, 36
    g = _grid(W, H)
    for y in range(4, H):
        half = max(1, int((y - 4) * 0.32)) + 1
        x1, x2 = 9 - half, 8 + half
        for x in range(max(0, x1), min(W, x2 + 1)):
            f = (x - x1) / max(1, (x2 - x1))
            g[y][x] = "L" if f < 0.25 else ("l" if f < 0.5 else ("m" if f < 0.8 else "d"))
    for x, y in [(7, 12), (8, 13), (6, 20), (7, 21), (10, 26), (9, 27)]:
        _put(g, x, y, "d")
    for y in range(2, 10):
        half = max(0, int((y - 2) * 0.5))
        for x in range(9 - half, 9 + half):
            _put(g, x, y, "s" if y < 6 else "S")
    _outline(g)
    return g


def block():
    """48x56 city block: concrete facade, window grid, entrance, roof parapet."""
    W, H = 48, 56
    g = _grid(W, H)
    _box(g, 2, 6, 45, 55, "w")
    _box(g, 1, 4, 46, 7, "b")                              # parapet
    _box(g, 1, 7, 46, 8, "B")
    for x in range(4, 44):
        g[9][x] = "S"                                      # shade under the roof
    for wy in range(12, 40, 9):                            # windows 4 rows
        for wx in (6, 19, 32):
            _box(g, wx, wy, wx + 9, wy + 6, "b")
            _box(g, wx + 1, wy + 1, wx + 8, wy + 5, "g")
            _box(g, wx + 4, wy + 1, wx + 4, wy + 5, "b")
            _put(g, wx + 2, wy + 2, "G")
            _put(g, wx + 3, wy + 2, "G")
            _box(g, wx - 1, wy + 7, wx + 10, wy + 7, "B")
    _box(g, 6, 42, 41, 44, "b")                            # entrance canopy
    _box(g, 7, 45, 40, 47, "y")
    _box(g, 16, 44, 31, 55, "b")                            # doors
    _box(g, 17, 45, 30, 55, "g")
    _box(g, 23, 45, 24, 55, "b")
    _box(g, 2, 55, 45, 55, "S")
    _outline(g)
    return g


def tower():
    """26x52 stone watchtower: crenellations, arrow slits, timber door."""
    W, H = 26, 52
    g = _grid(W, H)
    for y in range(10, 52):                                 # body
        for x in range(3, 23):
            g[y][x] = "w" if (y // 4) % 2 else "W"
    for y in range(10, 52, 4):                              # stone courses
        for x in range(3, 23):
            g[y][x] = "b"
    for x in range(3, 23, 5):
        for y in range(11, 51):
            if g[y][x] not in "b":
                g[y][x] = "b"
    for cx in (3, 9, 15, 21):                               # crenellations
        _box(g, cx, 4, cx + 2, 11, "W")
        _box(g, cx, 4, cx + 2, 5, "b")
    _box(g, 3, 9, 22, 10, "b")
    for wy in (16, 30):                                     # arrow slits
        _box(g, 12, wy, 13, wy + 4, "k")
    _box(g, 9, 40, 16, 51, "b")                             # door
    _box(g, 10, 41, 15, 51, "o")
    _box(g, 10, 45, 15, 45, "i")
    _put(g, 14, 46, "l")
    _box(g, 2, 51, 23, 51, "S")
    _outline(g)
    return g


# --------------------------------------------------------------------- pack


PALETTES = {
    "pine": {"k": "#16260f", "d": "#244a1c", "m": "#3f7530", "l": "#5da345",
             "t": "#6b4a2c", "u": "#4a3220"},
    "oak": {"k": "#1a2a14", "D": "#1f4419", "d": "#2b5a22", "m": "#3f7a2c",
            "l": "#59a03c", "L": "#7cc954", "t": "#6b4a2c", "T": "#8a6238", "u": "#4a3220"},
    "bush": {"k": "#16260f", "d": "#244a1c", "l": "#3f7530", "L": "#5da345", "b": "#c9434a"},
    "boulder": {"k": "#25282c", "d": "#4a4e54", "m": "#666b72", "l": "#8b9198",
                "L": "#a8aeb5", "g": "#4a7a3a"},
    "cottage": {"k": "#241713", "q": "#b8503a", "Q": "#9c3f2d", "r": "#7d3022",
                "R": "#d4705a", "e": "#5e2418", "w": "#d8c8a8", "b": "#6b4a2c",
                "s": "#8b8f96", "c": "#8fc7d8", "n": "#5a3a22", "o": "#7a5230",
                "z": "#c2a06a", "m": "#6f757c", "d": "#4a4e54"},
    "palm": {"k": "#1a2418", "d": "#2f6b32", "l": "#47913f", "L": "#65ab4e",
             "t": "#8a6238", "u": "#5b3d26", "c": "#6b4a2c"},
    "spire": {"k": "#2a2622", "D": "#474039", "d": "#5d554c", "m": "#736a5f",
              "l": "#8c8274", "L": "#a59a8a", "s": "#f2f8fc", "S": "#c6d8e6"},
    "block": {"k": "#1b1d20", "b": "#3f444a", "B": "#555b62", "w": "#8b9198",
              "W": "#a2a9b3", "S": "#6b7078", "g": "#7fb4c8", "G": "#cfe8f2",
              "y": "#c9b45a"},
    "tower": {"k": "#241f1a", "b": "#5f564a", "w": "#8b8272", "W": "#9d9484",
              "o": "#6b4a2c", "i": "#3a3d42", "l": "#e8c46a", "S": "#4a443c"},
    "inn": {"k": "#241a12", "t": "#8a5f3a", "T": "#a3744a", "u": "#5b3d26",
            "w": "#e8dfc8", "W": "#f6f0dd", "s": "#c2b9a4", "S": "#8a8474",
            "r": "#4a6b7a", "R": "#5f8496", "q": "#3a5561", "Q": "#2f444d",
            "b": "#8a4a3a", "B": "#a95b46", "m": "#6b7078", "M": "#8b9198",
            "n": "#4a4e54", "g": "#8fc7d8", "G": "#d6ecf4", "c": "#a8323f",
            "o": "#6b4a2c", "O": "#8a6238", "i": "#3a3d42", "l": "#f2d27a",
            "f": "#c9434a", "F": "#4a7a3a", "y": "#d8b25a", "h": "#f6e3a8"},
}

def _city_pal(wall, glass="#8fb8d0", roof="#4a5058", band="#3a4048",
              door="#4a3a2c", awn="#c9434a", awn2="#e8e0d0"):
    """Facade palette: the same keys _facade draws with, different hues."""
    return {"k": "#1c1f24", "w": wall, "W": wall, "r": roof, "R": "#2f343a",
            "b": band, "g": glass, "G": "#d8ecf6", "a": awn, "A": awn2, "d": door}


BUILDERS = {"pine": pine, "oak": oak, "bush": bush, "boulder": boulder,
            "cottage": cottage, "inn": inn, "palm": palm, "spire": spire,
            "block": block, "tower": tower,
            "shop": shop, "brownstone": brownstone, "apartment": apartment,
            "office": office, "tower_hi": tower_hi, "cafe": cafe,
            "lamp": lamp, "car": car, "planter": planter}

EXTRA_PALETTES = {
    "shop": _city_pal("#c9b79c", glass="#9fc4d8", roof="#6b4a3a", band="#5a4230",
                      awn="#c9434a"),
    "brownstone": _city_pal("#a05a44", glass="#9fc4d8", roof="#5a3a2c", band="#6b4234",
                            awn="#3f6b4a"),
    "apartment": _city_pal("#b9b3a6", glass="#8fb8d0", roof="#4a5058", band="#7d776c",
                           awn="#4a6b8a"),
    "office": _city_pal("#8b9198", glass="#6f9fc4", roof="#3a4048", band="#5d626a",
                        awn="#2f343a"),
    "tower_hi": _city_pal("#7d848c", glass="#5f93b8", roof="#2f343a", band="#4a5058",
                          awn="#2f343a"),
    "cafe": _city_pal("#e0d0b0", glass="#9fc4d8", roof="#8a4a3a", band="#6b4a34",
                      awn="#3f7a4a"),
    "lamp": {"k": "#1c1f24", "K": "#2f343a", "l": "#f2d27a"},
    "car": {"k": "#1c1f24", "K": "#2f343a", "c": "#c9434a", "G": "#cfe8f2", "y": "#f2d27a"},
    "planter": {"k": "#1c1f24", "d": "#5a3a22", "K": "#3a2a1a", "t": "#6b4a2c",
                "L": "#7cc954", "l": "#3f7a2c"},
}


def write_props(out: Path) -> list[str]:
    """Write every prop recipe into ``out/props`` and return the names."""
    pdir = Path(out) / "props"
    pdir.mkdir(parents=True, exist_ok=True)
    names = []
    for name, fn in BUILDERS.items():
        pal = PALETTES.get(name) or EXTRA_PALETTES[name]
        spec = _recipe(name, fn(), pal)
        (pdir / f"{name}.json").write_text(
            json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
        names.append(name)
    detail = _detail_frames()
    (pdir / "detail.json").write_text(
        json.dumps(detail, ensure_ascii=False, indent=1), encoding="utf-8")
    names.append("detail")
    return names




