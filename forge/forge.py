#!/usr/bin/env python3
"""forge.py — render pixel-art sprites into game-ready PNG assets.

  python forge.py                          # render every monster (idle only)
  python forge.py --out art --scale 8      # custom output dir and preview zoom
  python forge.py --anims all              # idle + float + walk + attack + hurt
  python forge.py --variants fire,ice      # recoloured copies of every monster
  python forge.py --list                   # show the registered monsters
  python forge.py --check                  # verify numpy + Pillow are importable

Outputs, per (monster, variant):
  <out>/monsters/<key>/<anim>_<i>.png    1x pixels, transparent, engine-ready
  <out>/monsters/<key>_f0.png            compatibility alias for idle frame 0/1
  <out>/preview/<key>/<anim>_<i>.png     zoomed preview (artist view)
  <out>/preview/<key>/_strip/anims.png    all animations, one strip per anim
  <out>/spritesheet_1x.png  / _8x.png    packed sheet, one row per animation
  <out>/sheet.json                       frame rects + timings for engines
  <out>/gallery.html                     contact sheet you can open in a browser
  <out>/manifest.json                    per-key metadata
"""
from __future__ import annotations

import argparse
import colorsys
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

try:
    import numpy as np  # noqa: F401
    from PIL import Image
except ModuleNotFoundError as exc:  # pragma: no cover - guidance path
    sys.stderr.write(
        f"pixel-forge: missing dependency ({exc.name}).\n"
        "  Use the workspace Python that ships numpy + Pillow. In DSH, call\n"
        "  load_workspace_dependencies and run that interpreter:\n"
        '    & "<python-from-load_workspace_dependencies>" forge.py --out art\n'
        "  Or: pip install numpy pillow\n"
    )
    raise SystemExit(2)

import bestiary as bs  # noqa: E402
import pixelforge as pf  # noqa: E402

FRAME = 34  # 32px art + 1px margin on each side, so the outline never clips
OUTLINE = (14, 9, 20)

# ------------------------------------------------------------------ animations
#
# A frame is (dx, dy, sy, sx) fed to pf.transform, which scales and translates
# the whole sprite with nearest-neighbour sampling, anchored to the bottom
# centre. Everything stays on the pixel grid — no blur, no sub-pixel motion.
#
# dy is negative upward. These are deliberately body-plan agnostic: a slime, a
# golem and a ghost can all share "walk" because the motion lives in squash,
# bob and lean rather than in articulated limbs, which 32x32 cannot carry.

ANIMS = {
    "idle":   [(0, 0, 1.00, 1.00), (0, 0, 0.94, 1.03)],
    "float":  [(0, 0, 1.00, 1.00), (0, -1, 1.00, 0.99),
               (0, -2, 0.98, 1.02), (0, -1, 1.00, 1.01)],
    "walk":   [(0, 0, 1.00, 1.00), (0, -2, 0.96, 1.03),
               (0, 0, 0.92, 1.04), (0, -2, 0.96, 1.03)],
    "attack": [(0, 0, 1.00, 1.00), (0, 1, 1.08, 0.95),
               (0, -2, 0.92, 1.05), (0, 0, 1.00, 1.00)],
    "hurt":   [(0, 1, 0.90, 1.06)],
}

# per-frame duration in ms, used for sheet.json and the gallery
TIMING = {"idle": 500, "float": 170, "walk": 130, "attack": 95, "hurt": 220}


def _sine_cycle(n: int, bob: float = 2.0, squash: float = 0.07, sway: float = 0.0):
    """An n-frame bob + squash cycle, as (dx, dy, sy, sx) tuples.

    More frames buy *smoothness*, not expression: the motion is still one
    whole-body bounce, because 32x32 has no limbs to articulate. An 8-frame
    cycle at the same fps reads softer than 4, and that is the entire gain.
    """
    out = []
    for i in range(n):
        p = 2 * math.pi * i / n
        breathe = 0.5 + 0.5 * math.cos(p)
        out.append((
            int(round(sway * math.sin(p))),
            -int(round(bob * (0.5 + 0.5 * math.sin(p)))),
            1.0 - squash * breathe,
            1.0 + squash * 0.45 * breathe,
        ))
    return out


# 8-frame variants, for when a 4-frame cycle looks steppy in motion
ANIMS["walk8"] = _sine_cycle(8, bob=2.0, squash=0.07, sway=1.0)
ANIMS["float8"] = _sine_cycle(8, bob=3.0, squash=0.03, sway=1.0)
TIMING["walk8"] = 65
TIMING["float8"] = 85

# -------------------------------------------------------------------- variants
#
# A variant rewrites every palette ramp by hue/saturation/lightness, so the same
# shape ships as a fire / ice / poison / shadow family. Hue drifts slightly from
# the dark end to the light end of each ramp to keep the "shadows cool, lights
# warm" convention the bestiary is authored against.

VARIANTS = {
    "none":   None,
    "fire":   {"hue": 16,  "sat": 1.18, "val": 1.06, "glow": (255, 140, 40)},
    "ice":    {"hue": 196, "sat": 0.62, "val": 1.18, "glow": (140, 220, 255)},
    "poison": {"hue": 82,  "sat": 1.28, "val": 1.02, "glow": (190, 255, 110)},
    "shadow": {"hue": 268, "sat": 0.46, "val": 0.70, "glow": (190, 150, 255)},
}


def variant_table(name: str, spec: dict) -> dict:
    """old rgb -> new rgb for one monster under one variant."""
    table = {}
    for ramp in bs.PALETTES.get(name, ()):
        n = max(len(ramp) - 1, 1)
        for i, colour in enumerate(ramp):
            r, g, b = (c / 255.0 for c in colour)
            _, light, sat = colorsys.rgb_to_hls(r, g, b)
            if sat < 0.04:                     # greys keep their value, no hue
                nr, ng, nb = r, g, b
                light = min(1.0, light * spec["val"])
            else:
                hue = (spec["hue"] / 360.0 + (i / n - 0.5) * 0.045) % 1.0
                nr, ng, nb = colorsys.hls_to_rgb(
                    hue, min(1.0, light * spec["val"]), min(1.0, sat * spec["sat"])
                )
            table[tuple(colour)] = (
                int(round(nr * 255)), int(round(ng * 255)), int(round(nb * 255))
            )
    return table


# --------------------------------------------------------------------- render


def key_of(name: str, variant: str) -> str:
    return name if variant == "none" else f"{name}@{variant}"


def build_frames(img, mask, glow, ops):
    out = []
    for dx, dy, sy, sx in ops:
        if dx == 0 and dy == 0 and sy == 1.0 and sx == 1.0:
            out.append((img, mask, glow))
        else:
            out.append(pf.transform(img, mask, glow, sy=sy, sx=sx, dy=dy, dx=dx))
    return out


def frame_sequence(name: str, img, mask, glow, gs, gcol, anim):
    """Frames for one animation, plus that animation's per-frame duration.

    A custom frame function wins over the procedural anim: structural motion
    (a lid opening, a door swinging) changes the silhouette, which a whole-sprite
    squash can never express.
    """
    custom = bs.FRAMES.get(name, {}).get(anim)
    if custom:
        items = [custom["fn"](i) for i in range(custom["count"])]
        return items, custom["ms"]
    return [(*t, gs, gcol) for t in build_frames(img, mask, glow, ANIMS[anim])], TIMING[anim]


def render_key(name: str, variant: str, anims, scale: int, glow_1x: bool):
    """Return per-frame PNGs for each renderable animation, plus glow metadata."""
    img, mask, glow, gs, gcol = bs.build(name)

    if variant != "none":
        spec = VARIANTS[variant]
        img = pf.recolour(img, variant_table(name, spec))
        gcol = spec["glow"]

    frames_1x, frames_big, anim_ms = {}, {}, {}
    scope = bs.ANIM_SCOPE.get(name)
    for anim in anims:
        if scope is not None and anim not in scope:
            continue
        custom = bs.FRAMES.get(name, {}).get(anim)
        if custom is None and anim not in ANIMS:
            continue
        items, ms = frame_sequence(name, img, mask, glow, gs, gcol, anim)
        ones, bigs = [], []
        for im, mk, gl, f_gs, f_col in items:
            one = pf.finish(im, mk, scale=1, outline=OUTLINE)
            if glow_1x and gl is not None and f_gs > 0:
                # ``finish`` blooms RGB but keeps alpha binary, so a 1x asset
                # loses its glow the moment alpha is respected. Write real
                # dithered pixels instead.
                #
                # Only for compact emitters (eyes, cracks): a body-scale glow
                # (a potion's liquid) already reads as emissive through colour,
                # and ringing its whole silhouette with 1px dots looks like
                # escaping sparks rather than light.
                frac = float(gl.sum()) / max(float(mk.sum()), 1.0)
                if frac <= 0.20:
                    arr = np.asarray(one.convert("RGBA")).copy()
                    arr = pf.add_glow_halo(
                        arr, gl, f_col, strength=min(f_gs, 0.55), radius=1
                    )
                    one = Image.fromarray(arr, "RGBA")
            ones.append(one)
            bigs.append(pf.finish(
                im, mk, scale=scale, glow=gl, glow_colour=f_col,
                glow_strength=f_gs, glow_radius=scale * 0.32,
            ))
        frames_1x[anim] = ones
        frames_big[anim] = bigs
        anim_ms[anim] = ms
    return frames_1x, frames_big, gs, gcol, anim_ms


GIF_BG = (18, 14, 26)


def save_gif(path: Path, frames, ms: int, hold: int = 4) -> None:
    """Write an animated GIF so the motion is visible without an engine.

    The last frame is held ``hold`` times longer than the others: an open-chest
    animation that immediately restarts reads as a flicker, not as a result.
    Frames are composited onto the dark preview background because GIF has no
    partial alpha.
    """
    if not frames:
        return
    pals = []
    for f in frames:
        base = Image.new("RGB", f.size, GIF_BG)
        base.paste(f, (0, 0), f)
        pals.append(base.convert("P", palette=Image.ADAPTIVE, colors=96))
    durations = [ms] * len(pals)
    durations[-1] = ms * hold
    # optimize=True silently merges frames that quantise to identical pixels,
    # which turned an 8-frame walk into 6 and desynced the timing. Keep every
    # frame: the whole point is that the sheet and the GIF agree.
    pals[0].save(path, save_all=True, append_images=pals[1:], duration=durations,
                 loop=0, optimize=False, disposal=2)


def write_assets(out: Path, keys, anims, scale: int, glow_1x: bool):
    (out / "monsters").mkdir(parents=True, exist_ok=True)
    (out / "preview").mkdir(parents=True, exist_ok=True)
    manifest, rows = {}, []

    for name, variant in keys:
        key = key_of(name, variant)
        frames_1x, frames_big, gs, gcol, anim_ms = render_key(
            name, variant, anims, scale, glow_1x)
        if not frames_1x:
            print(f"  {key}: no renderable animations, skipped")
            continue

        (out / "monsters" / key).mkdir(parents=True, exist_ok=True)
        (out / "preview" / key).mkdir(parents=True, exist_ok=True)

        for anim in frames_1x:
            for i, (one, big) in enumerate(zip(frames_1x[anim], frames_big[anim])):
                one.save(out / "monsters" / key / f"{anim}_{i}.png")
                big.save(out / "preview" / key / f"{anim}_{i}.png")
            # one horizontal strip per animation, for the gallery and for CSS
            strip = Image.new(
                "RGBA",
                (frames_big[anim][0].width * len(frames_big[anim]),
                 frames_big[anim][0].height),
                (0, 0, 0, 0),
            )
            for i, big in enumerate(frames_big[anim]):
                strip.paste(big, (i * big.width, 0), big)
            strip.save(out / "preview" / key / f"{anim}_strip.png")
            save_gif(out / "preview" / key / f"{anim}.gif", frames_big[anim],
                     anim_ms[anim])
            rows.append((key, anim, frames_1x[anim], anim_ms[anim]))

        # compatibility aliases so older workflows keep resolving
        for i, one in enumerate(frames_1x["idle"] if "idle" in frames_1x else []):
            one.save(out / "monsters" / f"{key}_f{i}.png")

        manifest[key] = {
            "name": name,
            "variant": variant,
            "frames": {a: len(frames_1x[a]) for a in frames_1x},
            "px": list(frames_1x[next(iter(frames_1x))][0].size),
            "glow_strength": gs,
            "glow_colour": list(gcol),
            "animations": {a: {"frames": len(frames_1x[a]), "ms": anim_ms[a]}
                           for a in frames_1x},
            "info": bs.INFO.get(name, {}),
        }
        anim_desc = " ".join(f"{a}:{len(frames_1x[a])}f" for a in frames_1x)
        print(f"  {key}: {anim_desc} @ {manifest[key]['px'][0]}x{manifest[key]['px'][1]} 1x")

    write_sheet(out, rows, scale)
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return manifest


def write_sheet(out: Path, rows, scale: int):
    """Pack one row per (key, anim) into a sheet and emit engine metadata.

    Cell size is derived from the data, not from FRAME, so a designer that
    returns a 64x64 or a 48x32 sprite packs correctly instead of being clipped.
    """
    if not rows:
        return
    cell_w = max(f.width for _, _, frames, _ in rows for f in frames)
    cell_h = max(f.height for _, _, frames, _ in rows for f in frames)
    cols = max(len(frames) for _, _, frames, _ in rows)
    sheet = Image.new("RGBA", (cell_w * cols, cell_h * len(rows)), (0, 0, 0, 0))

    meta_frames, meta_anims = [], {}
    for r, (key, anim, frames, ms) in enumerate(rows):
        names = []
        for c, f in enumerate(frames):
            x, y = c * cell_w, r * cell_h
            ox, oy = x + (cell_w - f.width) // 2, y + (cell_h - f.height) // 2
            sheet.paste(f, (ox, oy), f)
            fname = f"{key}@{anim}_{c}"
            meta_frames.append(
                {"name": fname, "x": ox, "y": oy, "w": f.width, "h": f.height})
            names.append(fname)
        meta_anims[f"{key}@{anim}"] = {"frames": names, "ms": ms}

    sheet.save(out / "spritesheet_1x.png")
    sheet.resize((sheet.width * max(2, scale), sheet.height * max(2, scale)),
                 Image.NEAREST).save(out / "spritesheet_8x.png")
    (out / "sheet.json").write_text(
        json.dumps(
            {
                "image": "spritesheet_1x.png",
                "cell": [cell_w, cell_h],
                "sheet": [sheet.width, sheet.height],
                "frames": meta_frames,
                "animations": meta_anims,
            },
            indent=2, ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"  spritesheet: {sheet.width}x{sheet.height} ({len(rows)} rows, cell {cell_w}x{cell_h})")


# -------------------------------------------------------------------- gallery


def hexes(ramps):
    out = []
    for ramp in ramps:
        out.extend("#%02x%02x%02x" % tuple(c) for c in ramp)
    return out


def write_gallery(out: Path, manifest):
    cards = []
    kf_rules = []
    kf_seen = set()

    def anim_div(key, anim, spec, cls="anim"):
        """A div that actually plays the animation, via a steps() sprite scroll."""
        p = out / "preview" / key / f"{anim}_strip.png"
        if not p.exists():
            return ""
        with Image.open(p) as im:
            n = max(spec["frames"], 1)
            fw, fh, total_w = im.width // n, im.height, im.width
        total = spec["ms"] * n
        cid = re.sub(r"[^A-Za-z0-9]", "_", f"{key}_{anim}")
        if cid not in kf_seen:
            kf_seen.add(cid)
            kf_rules.append(
                f"@keyframes k_{cid}{{from{{background-position:0 0}}"
                f"to{{background-position:-{total_w}px 0}}}}"
            )
        return (
            f'<div class="{cls}" style="width:{fw}px;height:{fh}px;'
            f"background-image:url('preview/{key}/{anim}_strip.png');"
            f'animation:k_{cid} {total}ms steps({n},end) infinite"></div>'
        )

    for key, meta in manifest.items():
        name = meta["name"]
        info = meta["info"]
        sw = "".join(f'<i style="background:{h}"></i>' for h in hexes(bs.PALETTES.get(name, ())))
        strips = []
        for anim, spec in meta["animations"].items():
            strips.append(
                f'<figure>{anim_div(key, anim, spec)}'
                f'<figcaption>{anim} · {spec["frames"]}f · {spec["ms"]}ms</figcaption></figure>'
            )
        variant = "" if meta["variant"] == "none" else f'<span class="badge">{meta["variant"]}</span>'
        hero = ""
        for anim in meta["animations"]:
            hero = anim_div(key, anim, meta["animations"][anim], cls="sprite")
            if hero:
                break
        cards.append(f"""
    <div class="card">
      <div class="art">{hero}</div>
      <div class="meta">
        <h4>{info.get('zh', name)} {variant}</h4>
        <div class="en">{info.get('en', name)} · {key}</div>
        <div class="sw">{sw}</div>
        <div class="specs">
          材质 <b>{info.get('material', '—')}</b><br>
          光照 <b>{info.get('light', '—')}</b><br>
          特征 <b>{info.get('traits', '—')}</b>
        </div>
        <div class="strips">{''.join(strips)}</div>
      </div>
    </div>""")

    duel = ""
    sk = manifest.get("slime_king")
    if sk and "idle" in sk["animations"]:
        sk_anim = anim_div("slime_king", "idle", sk["animations"]["idle"])
        duel = f"""
  <h2>路线对照 · 同一条史莱姆王</h2>
  <p class="note">左边是「拿 div 拼」的典型产物，右边是像素管线的产物。成本都是 0，差别在于<strong>有没有光</strong>。</p>
  <div class="duel">
    <div class="slot">
      <h3>div + border-radius</h3><span class="badge">常见默认做法</span>
      <div class="stage">
        <div class="naive">
          <div class="n-crown"></div><div class="n-eye l"></div><div class="n-eye r"></div><div class="n-mouth"></div>
        </div>
      </div>
      <p class="verdict">形体靠 <code>border-radius</code> 猜，明暗只有一圈渐变，<b>无材质、无体积</b>，放大边缘发虚。</p>
    </div>
    <div class="slot win">
      <h3>pixelforge 像素管线</h3><span class="badge good">本技能</span>
      <div class="stage">{sk_anim}</div>
      <p class="verdict">半球法线给体积，六阶色带给材质，硬描边给剪影，<b>每颗像素都是被指定的</b>。</p>
    </div>
  </div>"""

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>像素图鉴 · pixel-forge</title>
<style>
  :root{{--bg:#0b0910;--panel:#15111d;--line:#2c2439;--ink:#ece7f6;--dim:#9a90b0;--accent:#9ee08a}}
  *{{box-sizing:border-box}}
  body{{margin:0;padding:48px 24px 80px;color:var(--ink);
       font:15px/1.65 "Segoe UI","PingFang SC","Microsoft YaHei",system-ui,sans-serif;
       background:radial-gradient(1100px 500px at 15% -10%,#241a3a 0%,transparent 60%),
                  radial-gradient(900px 420px at 95% 0%,#1a2b22 0%,transparent 55%),var(--bg)}}
  .wrap{{max-width:1120px;margin:0 auto}}
  h1{{font-size:28px;margin:0 0 8px}} h1 span{{color:var(--accent)}}
  .sub{{color:var(--dim);margin:0 0 34px;font-size:14px}}
  h2{{font-size:16px;margin:48px 0 6px;letter-spacing:1px;text-transform:uppercase;color:var(--dim)}}
  h2::before{{content:"";display:inline-block;width:6px;height:6px;border-radius:50%;
             background:var(--accent);margin-right:10px;vertical-align:middle}}
  .note{{color:var(--dim);font-size:13.5px;margin:0 0 18px;max-width:760px}}
  .cards{{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:18px;margin-top:20px}}
  .card{{background:var(--panel);border:1px solid var(--line);border-radius:16px;overflow:hidden}}
  .card .art{{height:210px;display:grid;place-items:center;border-bottom:1px solid var(--line);
             background:radial-gradient(circle at 50% 42%,#201a2e 0%,#0f0c16 70%)}}
  .card .art .sprite{{image-rendering:pixelated;background-repeat:no-repeat;zoom:0.55}}
  .card .meta{{padding:14px 16px 18px}}
  .card h4{{margin:0 0 2px;font-size:16px}}
  .card .en{{color:var(--dim);font-size:12px;letter-spacing:1px;margin-bottom:10px;word-break:break-all}}
  .sw{{display:flex;gap:4px;margin:0 0 12px;flex-wrap:wrap}}
  .sw i{{width:15px;height:15px;border-radius:4px;display:block;border:1px solid #0006}}
  .specs{{font-size:12.5px;color:var(--dim);line-height:1.8}} .specs b{{color:var(--ink);font-weight:500}}
  .strips{{display:flex;flex-direction:column;gap:8px;margin-top:14px;padding-top:12px;
          border-top:1px solid var(--line)}}
  .strips figure{{margin:0;display:flex;align-items:center;gap:10px}}
  .strips img{{image-rendering:pixelated;height:40px;width:auto;background:#0d0a14;border-radius:6px}}
  .strips .anim{{image-rendering:pixelated;background-repeat:no-repeat;background-color:#0d0a14;
                border-radius:6px;zoom:0.4}}
  .strips figcaption{{font-size:11px;color:var(--dim);letter-spacing:.5px}}
  .duel{{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-top:20px}}
  .slot{{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:18px;
        display:flex;flex-direction:column;align-items:center;gap:14px}}
  .slot.win{{border-color:#3d6b45;box-shadow:0 0 0 1px #3d6b45,0 18px 50px -30px #63b86c}}
  .slot h3{{margin:0;font-size:14px}}
  .badge{{font-size:11px;padding:2px 9px;border-radius:99px;border:1px solid var(--line);
         color:var(--dim);margin-left:6px;vertical-align:middle}}
  .badge.good{{color:#a9f0a0;border-color:#3d6b45;background:#16261a}}
  .stage{{width:300px;height:300px;border-radius:12px;display:grid;place-items:center;
         border:1px solid #221b2e;background:linear-gradient(0deg,#100d18 0 62%,#0e0b14 62% 100%)}}
  .stage .sprite{{height:250px;width:auto;image-rendering:pixelated}}
  .verdict{{font-size:13px;color:var(--dim);text-align:center;min-height:38px}}
  .verdict b{{color:var(--ink)}}
  .naive{{position:relative;width:190px;height:150px;
         background:linear-gradient(160deg,#8fe07d,#4c9a5a 60%,#357a49);
         border-radius:52% 52% 46% 46%/62% 62% 42% 42%;
         box-shadow:inset -14px -18px 34px #1d4a2f88,0 10px 26px #0008}}
  .naive::after{{content:"";position:absolute;left:26px;top:18px;width:52px;height:30px;
                background:#e8ffd0;opacity:.5;border-radius:50%;filter:blur(3px)}}
  .n-eye{{position:absolute;top:56px;width:26px;height:32px;background:#0d1a12;border-radius:50%}}
  .n-eye.l{{left:46px}} .n-eye.r{{right:46px}}
  .n-eye::after{{content:"";position:absolute;left:5px;top:6px;width:9px;height:11px;background:#fff;border-radius:50%}}
  .n-mouth{{position:absolute;left:50%;top:104px;transform:translateX(-50%);width:44px;height:16px;
           background:#2a0f14;border-radius:0 0 22px 22px}}
  .n-crown{{position:absolute;left:50%;top:-30px;transform:translateX(-50%);width:84px;height:34px;
           background:#d9a441;clip-path:polygon(0 100%,0 40%,18% 60%,26% 0,50% 46%,74% 0,82% 60%,100% 40%,100% 100%)}}
  .sheet{{width:100%;max-width:520px;image-rendering:pixelated;display:block;margin-top:18px;
         border:1px solid var(--line);border-radius:12px;background:#0f0c16;padding:14px}}
  code{{background:#1d1828;border:1px solid var(--line);border-radius:5px;padding:1px 6px;font-size:12.5px}}
  @media(max-width:860px){{.duel{{grid-template-columns:1fr}}}}
  {''.join(kf_rules)}
</style>
</head>
<body><div class="wrap">
  <h1>像素图鉴 · <span>pixel-forge</span></h1>
  <p class="sub">{len(manifest)} 个精灵 · 32×32 像素 · 透明底 · 统一左上主光源 · 帧与配色全部由参数生成</p>
  {duel}
  <h2>成品</h2>
  <div class="cards">{''.join(cards)}</div>
  <h2>精灵表</h2>
  <p class="note">每格 34×34（32×32 画布 + 1px 描边留白），一行一个动画。帧矩形与时序见 <code>sheet.json</code>。</p>
  <img class="sheet" src="spritesheet_8x.png" alt="spritesheet">
</div></body></html>
"""
    (out / "gallery.html").write_text(html, encoding="utf-8")


# ----------------------------------------------------------------------- main


def load_extra(path: str) -> None:
    """Import a project-local module and let it register monsters on the bestiary."""
    import importlib.util

    p = Path(path).expanduser().resolve()
    if not p.exists():
        sys.stderr.write(f"pixel-forge: --extra not found: {p}\n")
        raise SystemExit(2)
    spec = importlib.util.spec_from_file_location(f"pixelforge_extra_{p.stem}", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    hook = getattr(mod, "register_monsters", None)
    if hook is None:
        sys.stderr.write(f"pixel-forge: {p} does not define register_monsters()\n")
        raise SystemExit(2)
    hook(bs)
    print(f"  + {p.name}")


def _split(value: str):
    return [v.strip() for v in re.split(r"[,\s]+", value) if v.strip()]


def main():
    try:  # keep the Chinese gallery names readable on cp936 consoles
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="Render pixel-art sprites to PNG assets.")
    ap.add_argument("--out", default="pixel-art-out", help="output directory (default: ./pixel-art-out)")
    ap.add_argument("--scale", type=int, default=10, help="preview zoom factor (default: 10)")
    ap.add_argument("--monsters", nargs="+", metavar="NAME", help="subset to render (default: all)")
    ap.add_argument("--anims", default="idle",
                    help="animations: idle,float,walk,attack,hurt or all (default: idle)")
    ap.add_argument("--variants", default="none",
                    help="colour variants: none,fire,ice,poison,shadow (default: none)")
    ap.add_argument("--no-glow-1x", action="store_true",
                    help="do not bake bloom into the 1x assets (previews still glow)")
    ap.add_argument(
        "--extra", action="append", default=[], metavar="FILE",
        help="project-local python file whose register_monsters(bestiary) adds monsters",
    )
    ap.add_argument("--tiles", default=None, metavar="NAMES",
                    help="render seamless material tiles instead of sprites: "
                         "grass,dirt,stone,sand,water or all")
    ap.add_argument("--tile-size", type=int, default=64,
                    help="tile edge in pixels (default: 64)")
    ap.add_argument("--autotile", default=None, metavar="NAMES",
                    help="build 47-tile terrain autotile sets (implies --tiles names)")
    ap.add_argument("--map", default=None, metavar="FILE",
                    help="render an ASCII map as layered autotile terrain")
    ap.add_argument("--props", action="store_true",
                    help="write the top-down prop recipes (pine, oak, inn, detail ...) and exit")
    ap.add_argument("--houses", action="store_true",
                    help="write the parametric medieval townhouses and exit")
    ap.add_argument("--scene-map", default=None, metavar="FILE",
                    help="build a pixelbolt scene manifest from an ASCII map")
    ap.add_argument("--scene-layout", default=None, metavar="FILE",
                    help="layout JSON for --scene-map: forest/yard ellipses, corridors, props")
    ap.add_argument("--scene-tilesets", default=None, metavar="FILE",
                    help="tileset manifest (name -> path) for --scene-map")
    ap.add_argument("--scene-tile", type=int, default=16,
                    help="tile edge for --scene-map (default: 16)")
    ap.add_argument("--list", action="store_true", help="list registered monsters and exit")
    ap.add_argument("--check", action="store_true", help="verify dependencies and exit")
    ap.add_argument('--studio', metavar='NAME|FILE.json', help='v2: list, all, preset(s) or layered JSON recipe')
    ap.add_argument('--size', help='studio canvas e.g. 320x180')
    ap.add_argument('--seed', type=int, help='studio random seed')
    ap.add_argument('--frames', type=int, help='studio loop frame count')
    ap.add_argument('--palette-from', help='studio: remap to dominant colours from a PNG')
    ap.add_argument('--project', metavar='STYLE.json', help='use project-owned designs and style rules')
    ap.add_argument('--normal-map', action='store_true', help='export a normal map of the first frame')
    args = ap.parse_args()
    if args.project and not args.studio:
        ap.error('--project requires --studio <recipe.json>')
    if args.studio is not None:
        import studio
        try:
            return studio.run(args)
        except (ValueError, TypeError, KeyError, IndexError, OSError) as exc:
            ap.error(f'studio: {exc}')

    for extra in args.extra:
        load_extra(extra)

    if args.list:
        for name in bs.MONSTERS:
            info = bs.INFO.get(name, {})
            print(f"  {name:<14} {info.get('zh','')}  {info.get('material','')}")
        return 0

    if args.check:
        print(f"  numpy {np.__version__}  Pillow {Image.__version__}  -> ok")
        print(f"  {len(bs.MONSTERS)} monsters registered: {', '.join(bs.MONSTERS)}")
        print(f"  animations: {', '.join(f'{k}={len(v)}f' for k, v in ANIMS.items())}")
        print(f"  variants:   {', '.join(VARIANTS)}")
        return 0

    out = Path(args.out).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)

    if args.map:
        import autotile as at

        src = Path(args.map).expanduser()
        if not src.exists():
            sys.stderr.write(f"pixel-forge: --map not found: {src}\n")
            return 2
        layers, mw, mh = at.parse_ascii(src.read_text(encoding="utf-8"))
        if not layers:
            sys.stderr.write("pixel-forge: --map has no terrain characters\n")
            return 2
        size = max(16, args.tile_size)
        print(f"pixel-forge map -> {out}")
        img = at.render_layers(layers, size)
        img.save(out / "map.png")
        img.resize((img.width * 2, img.height * 2), Image.NEAREST).save(out / "map_2x.png")
        (out / "map.json").write_text(
            json.dumps(
                {
                    "tile": size, "grid": [mw, mh],
                    "layers": [m for _, m in layers],
                    "legend": at.CHAR_TO_MATERIAL,
                },
                indent=2, ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        print(f"  {mw}x{mh} cells, layers: {' -> '.join(m for _, m in layers)}")
        return 0

    if args.houses:
        import houses as hs

        names = hs.write_houses(out)
        print(f"pixel-forge houses -> {out / 'houses'}")
        print(f"  {len(names)} variants")
        return 0

    if args.props:
        import props as pr

        names = pr.write_props(out)
        print(f"pixel-forge props -> {out / 'props'}")
        print(f"  {', '.join(names)}")
        return 0

    if args.scene_map:
        import scene as sc

        src = Path(args.scene_map).expanduser()
        if not src.exists():
            sys.stderr.write(f"pixel-forge: --scene-map not found: {src}\n")
            return 2
        layout_path = Path(args.scene_layout).expanduser() if args.scene_layout \
            else src.with_suffix(".layout.json")
        layout = json.loads(layout_path.read_text(encoding="utf-8")) if layout_path.exists() else {}
        ts = None
        if args.scene_tilesets:
            ts = json.loads(Path(args.scene_tilesets).expanduser().read_text(encoding="utf-8"))
        scene_path = sc.write(src, out, layout, ts, tile=max(8, args.scene_tile))
        scene = json.loads(scene_path.read_text(encoding="utf-8"))
        print(f"pixel-forge scene -> {scene_path}")
        print(f"  {scene['width']}x{scene['height']}px, "
              f"{len(scene['instances'])} instances, "
              f"{sum(1 for i in scene['instances'] if 'tilemap' in i)} tilemaps")
        if not layout:
            print(f"  no layout found ({layout_path.name}); terrain only")
        return 0

    if args.autotile:
        import autotile as at
        import tiles as tl

        mats = list(tl.MATERIALS) if args.autotile.strip().lower() in ("all", "*") else _split(args.autotile)
        bad_a = [t for t in mats if t not in tl.MATERIALS]
        if bad_a:
            sys.stderr.write(f"pixel-forge: unknown tile(s): {', '.join(bad_a)}\n")
            sys.stderr.write(f"  known: {', '.join(tl.MATERIALS)}\n")
            return 2
        print(f"pixel-forge autotile -> {out}")
        at.write_autotile(out, mats, max(16, args.tile_size))
        print(f"  autotile.json: {out / 'autotile.json'}")
        return 0

    if args.tiles:
        import tiles as tl

        tiles = list(tl.MATERIALS) if args.tiles.strip().lower() in ("all", "*") else _split(args.tiles)
        bad_t = [t for t in tiles if t not in tl.MATERIALS]
        if bad_t:
            sys.stderr.write(f"pixel-forge: unknown tile(s): {', '.join(bad_t)}\n")
            sys.stderr.write(f"  known: {', '.join(tl.MATERIALS)}\n")
            return 2
        print(f"pixel-forge tiles -> {out}")
        tl.write_tiles(out, tiles, max(8, args.tile_size))
        print(f"  tiles.json: {out / 'tiles.json'}")
        return 0

    names = args.monsters or bs.MONSTERS
    unknown = [n for n in names if n not in bs.DESIGNERS]
    if unknown:
        sys.stderr.write(f"pixel-forge: unknown monster(s): {', '.join(unknown)}\n")
        sys.stderr.write(f"  known: {', '.join(bs.MONSTERS)}\n")
        return 2

    custom_anims = sorted({a for n in names for a in bs.FRAMES.get(n, {})})
    available = list(ANIMS) + [a for a in custom_anims if a not in ANIMS]
    anims = available if args.anims.strip().lower() == "all" else _split(args.anims)
    bad = [a for a in anims if a not in ANIMS and a not in custom_anims]
    if bad:
        sys.stderr.write(f"pixel-forge: unknown animation(s): {', '.join(bad)}\n")
        sys.stderr.write(f"  known: {', '.join(available)}\n")
        return 2

    variants = _split(args.variants)
    bad_v = [v for v in variants if v not in VARIANTS]
    if bad_v:
        sys.stderr.write(f"pixel-forge: unknown variant(s): {', '.join(bad_v)}\n")
        sys.stderr.write(f"  known: {', '.join(VARIANTS)}\n")
        return 2

    out = Path(args.out).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    print(f"pixel-forge -> {out}")
    keys = [(n, v) for n in names for v in variants]
    manifest = write_assets(out, keys, anims, max(2, args.scale), not args.no_glow_1x)
    write_gallery(out, manifest)
    print(f"  gallery: {out / 'gallery.html'}")
    print(f"  sheet:   {out / 'sheet.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
