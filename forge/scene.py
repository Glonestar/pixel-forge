"""scene.py 閳?turn an ASCII map into a pixelbolt scene manifest.

The scene is built in layers, each one a separate tilemap in the manifest:

    terrain     3-material corner autotile (water / sand / grass) with variants
    road        cobbled blob autotile over the road cells
    deep-water  every water cell, dark
    shallow     water within `shelf` cells of land, light
    tree-shade  ragged band of darker grass under the forest edge
    forest      leaf-litter floor under the woods
    yard        trodden ground around buildings
    scatter-*   per-cell detail (flowers, tufts, pebbles, ripples, foam, cracks)

    python -B forge.py --scene-map map.txt --scene-layout layout.json --out art

writes art/scene.json plus a copy of the mask rows, ready for `pixelbolt scene`.
Revisions come from a tileset manifest, because compiled autotile sets live in
the pixelbolt store and are addressed by revision id.
"""
from __future__ import annotations

import json
from collections import deque
from pathlib import Path

import props as pr

CHAR = {"g": "grass", "s": "sand", "w": "water", "t": "stone", "d": "grass"}

# Recipes pulled out of a pixelbolt export (see pixel-art/extract_tilesets.py). Paths are
# relative to the pixelbolt server root, so the scene renders from the CLI as well as
# from the MCP server; no revision store is needed.
DEFAULT_TILESETS = {
    "ground": {"recipe": "tilesets/ground.json", "mode": "corner", "frame": "ground-{corners}"},
    "road": {"recipe": "tilesets/road.json", "mode": "blob", "frame": "road-{mask}-{variant}",
             "variants": ["b", "c"]},
    "deep": {"recipe": "tilesets/deep.json", "mode": "blob", "frame": "deep-{mask}"},
    "shallow": {"recipe": "tilesets/shallow.json", "mode": "blob", "frame": "shallow-{mask}"},
    "forest": {"recipe": "tilesets/forest.json", "mode": "blob", "frame": "forest-{mask}"},
    "trodden": {"recipe": "tilesets/trodden.json", "mode": "blob", "frame": "trodden-{mask}"},
    "grassedge": {"recipe": "tilesets/grassedge.json", "mode": "blob", "frame": "grassedge-{mask}"},
    "rock": {"recipe": "tilesets/rock.json", "mode": "blob", "frame": "rock-{mask}"},
    "snow": {"recipe": "tilesets/snow.json", "mode": "blob", "frame": "snow-{mask}"},
    "pave": {"recipe": "tilesets/pave.json", "mode": "blob", "frame": "pave-{mask}"},
    "asphalt": {"recipe": "tilesets/asphalt.json", "mode": "blob",
                "frame": "asphalt-{mask}-{variant}", "variants": ["b", "c"]},
}

# how each material's legend entry is written; variants are weighted picks
LEGENDS = {
    "grass": [("ground-{corners}", 4), ("ground-{corners}-b", 3),
              ("ground-{corners}-c", 2), ("ground-{corners}-d", 1)],
    "sand": [("ground-{corners}", 4), ("ground-{corners}-b", 1)],
    "water": [("ground-{corners}", 4), ("ground-{corners}-b", 1)],
    "stone": [("ground-{corners}", 1)],
}

SCATTER = {
    "scatter-grass": (17, [("mushroom", 0.02), ("pebbles", 0.05), ("flowers", 0.07), ("tuft", 0.16)]),
    "scatter-water": (29, [("ripple", 0.09), ("sparkle", 0.05)]),
    "shore-foam": (41, [("foam", 0.40)]),
    "road-detail": (53, [("cracks", 0.08), ("pebbles", 0.12), ("tuft", 0.06)]),
}


# ------------------------------------------------------------------- masks


def _hash(x: int, y: int, seed: int = 0) -> float:
    n = (x * 374761393 + y * 668265263 + seed * 1442695040) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65536.0


def _blank(w: int, h: int):
    return [["."] * w for _ in range(h)]


def _rows(w: int, h: int, cells) -> list[str]:
    return ["".join("#" if (x, y) in cells else "." for x in range(w)) for y in range(h)]


def _blob_cells(w: int, h: int, shapes, seed: int) -> set:
    """Overlapping ellipses with a hashed edge, so the border is not a rectangle."""
    cells = set()
    for cx, cy, rx, ry in shapes:
        for y in range(h):
            for x in range(w):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if d + 0.22 * _hash(x, y, seed) <= 1.0:
                    cells.add((x, y))
    return cells


def _tidy(cells: set, rounds: int = 3) -> set:
    for _ in range(rounds):
        drop = {p for p in cells
                if sum(1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                       if (p[0] + dx, p[1] + dy) in cells) < 2}
        cells = cells - drop
    return cells


def _largest(cells: set) -> set:
    seen, best = set(), set()
    for start in cells:
        if start in seen:
            continue
        stack, comp = [start], set()
        while stack:
            p = stack.pop()
            if p in seen or p not in cells:
                continue
            seen.add(p)
            comp.add(p)
            stack += [(p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)]
        best = comp if len(comp) > len(best) else best
    return best


def _dist(cells: set, w: int, h: int, limit: int) -> dict:
    d = {p: 0 for p in cells}
    q = deque(cells)
    while q:
        x, y = q.popleft()
        if d[(x, y)] >= limit:
            continue
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if 0 <= n[0] < w and 0 <= n[1] < h and n not in d:
                d[n] = d[(x, y)] + 1
                q.append(n)
    return d


# ------------------------------------------------------------------- build


def _prop_size(name: str) -> tuple[int, int]:
    g = pr.BUILDERS[name]()
    return len(g[0]), len(g)


def build(map_path: Path, layout: dict, tilesets: dict | None = None,
          tile: int = 16, name: str | None = None) -> dict:
    rows = [r.strip() for r in Path(map_path).read_text(encoding="utf-8").split() if r.strip()]
    h, w = len(rows), len(rows[0])
    grid = [list(r) for r in rows]

    water = {(x, y) for y in range(h) for x in range(w) if grid[y][x] == "w"}
    sand = {(x, y) for y in range(h) for x in range(w) if grid[y][x] == "s"}
    road = {(x, y) for y in range(h) for x in range(w) if grid[y][x] == "t"}

    blob_map = layout.get("blobs", {})
    base = ["".join(ch if ch in "gsw" else "g" for ch in r) for r in rows]

    forest = _largest(_tidy(_blob_cells(w, h, layout.get("forest", []), layout.get("forestSeed", 11)))) \
        if layout.get("forest") else set()
    yard = _largest(_tidy(_blob_cells(w, h, layout.get("yard", []), layout.get("yardSeed", 5)))) \
        if layout.get("yard") else set()
    for cor in layout.get("corridors", []):
        for y in range(cor["y1"], cor["y2"] + 1):
            for x in range(cor["x1"], cor["x2"] + 1):
                yard.add((x, y))
    forest = {(x, y) for x, y in forest if grid[y][x] == "g"}
    yard = {(x, y) for x, y in yard if grid[y][x] in "gt"}

    inland = {(x, y) for y in range(h) for x in range(w)
              if grid[y][x] == "g" and (x, y) not in forest and (x, y) not in yard}
    shade_d = _dist(forest, w, h, 3)
    shade = {p for p in inland if p in shade_d and (shade_d[p] <= 1 or _hash(p[0], p[1], 7) > 0.45)}

    wdist = _dist({(x, y) for y in range(h) for x in range(w) if (x, y) not in water}, w, h, 4)
    shallow = {p for p in water if wdist.get(p, 99) <= layout.get("shelf", 2)}
    foam = {p for p in water
            if any((p[0] + dx, p[1] + dy) in sand for dx in (-1, 0, 1) for dy in (-1, 0, 1))}

    ts = dict(DEFAULT_TILESETS)
    ts.update(tilesets or {})

    def tilemap(asset: str, mask_rows: list[str], seed: int, legend: dict,
                name: str | None = None) -> dict:
        return {"asset": asset, "at": [0, 0], "name": name or asset,
                "tilemap": {"tile": [tile, tile], "rows": mask_rows,
                            "legend": legend, "seed": seed}}

    instances = []

    def terrain_legend():
        out = {}
        used = {ch for row in base for ch in row}
        for ch, mat in CHAR.items():
            if ch not in used:
                continue
            frames = LEGENDS[mat]
            if len(frames) == 1:
                out[ch] = {"autotile": "corner", "frame": frames[0][0]}
            else:
                out[ch] = {"autotile": "corner",
                           "frames": [f for f, _ in frames],
                           "weights": [wt for _, wt in frames]}
        return out

    instances.append(tilemap("ground", base, layout.get("terrainSeed", 7),
                             terrain_legend(), name="terrain"))
    if road:
        rs = ts["road"]
        if rs.get("variants"):
            frames = [rs["frame"].replace("{variant}", v) for v in rs["variants"]]
            legend = {"#": {"autotile": "blob", "frames": frames,
                            "weights": [3] + [2] * (len(frames) - 1)}}
        else:
            legend = {"#": {"autotile": "blob", "frame": rs["frame"]}}
        instances.append(tilemap("road", _rows(w, h, road), 15, legend, name="road"))
    for ch, asset in blob_map.items():
        cells = {(x, y) for y in range(h) for x in range(w) if grid[y][x] == ch}
        if not cells:
            continue
        spec = ts[asset]
        if spec.get("variants"):
            legend = {"#": {"autotile": "blob",
                            "frames": [spec["frame"].replace("{variant}", v) for v in spec["variants"]],
                            "weights": [3] + [2] * (len(spec["variants"]) - 1)}}
        else:
            legend = {"#": {"autotile": "blob", "frame": spec["frame"]}}
        instances.append(tilemap(asset, _rows(w, h, cells), 21,
                                 legend, name=asset))
    if water:
        instances.append(tilemap("deep", _rows(w, h, water), 4, name="deep-water", legend=
                                 {"#": {"autotile": "blob", "frame": ts["deep"]["frame"]}}))
    if shallow:
        instances.append(tilemap("shallow", _rows(w, h, shallow), 8, name="shallow-water", legend=
                                 {"#": {"autotile": "blob", "frame": ts["shallow"]["frame"]}}))
    if shade:
        instances.append({"asset": "grassedge", "at": [0, 0], "name": "tree-shade",
                          "tilemap": {"tile": [tile, tile], "rows": _rows(w, h, shade),
                                      "seed": 12,
                                      "legend": {"#": {"autotile": "blob",
                                                       "frame": ts["grassedge"]["frame"]}}}})
    if forest:
        instances.append(tilemap("forest", _rows(w, h, forest), 3, name="forest-floor", legend=
                                 {"#": {"autotile": "blob", "frame": ts["forest"]["frame"]}}))
    if yard:
        instances.append(tilemap("trodden", _rows(w, h, yard), 6, name="yard", legend=
                                 {"#": {"autotile": "blob", "frame": ts["trodden"]["frame"]}}))

    scatter_rows = {
        "scatter-grass": inland,
        "scatter-water": water,
        "shore-foam": foam,
        "road-detail": road,
    }
    for nm, cells in scatter_rows.items():
        if not cells:
            continue
        seed, table = SCATTER[nm]
        rules = [{"frame": f, "chance": c, "stop": True} for f, c in table]
        instances.append({"asset": "detail", "at": [0, 0], "name": nm,
                          "tilemap": {"tile": [tile, tile], "rows": _rows(w, h, cells),
                                      "seed": seed,
                                      "legend": {"#": {"rules": rules}}}})

    for ex in layout.get("extra", []):
        instances.append({"asset": ex.get("asset", "detail"), "at": [0, 0],
                          "name": ex.get("name", "extra"),
                          "tilemap": {"tile": [tile, tile], "rows": ex["rows"],
                                      "seed": ex.get("seed", 1),
                                      "legend": {"#": {"frame": ex["frame"]}}}})

    for p in layout.get("props", []):
        asset = p["asset"]
        pw, ph = _prop_size(asset)
        x = int(float(p["col"]) * tile + tile / 2 - pw / 2 + p.get("dx", 0))
        y = int(float(p["row"]) * tile + tile + p.get("dy", 0))
        inst = {"asset": asset, "at": [x, y], "name": p.get("name", asset),
                "anchor": [0, ph]}
        if p.get("shadow", True):
            inst["shadow"] = True
        if p.get("sort", True):
            inst["sort"] = "ground"
        instances.append(inst)

    prefix = layout.get("recipePrefix", "")
    assets = {k: {"recipe": prefix + v["recipe"]} for k, v in ts.items()}
    for nm in set(pr.BUILDERS) | {"detail"}:
        assets[nm] = {"recipe": f"{prefix}props/{nm}.json"}

    return {
        "format": "pixelforge-scene",
        "version": 1,
        "name": name or layout.get("name") or Path(map_path).stem,
        "width": w * tile,
        "height": h * tile,
        "background": layout.get("background", "#1e2233"),
        "assets": assets,
        "instances": instances,
        "lighting": layout.get("lighting", {
            "ambient": 0.84,
            "lights": [{"sun": [0.55, 0.85], "color": "#ffd9a0", "strength": 0.55}],
            "scope": "all",
        }),
    }


def write(map_path: Path, out: Path, layout: dict, tilesets: dict | None = None,
          tile: int = 16) -> Path:
    scene = build(map_path, layout, tilesets, tile)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "scene.json"
    path.write_text(json.dumps(scene, ensure_ascii=False, indent=1), encoding="utf-8")
    return path







