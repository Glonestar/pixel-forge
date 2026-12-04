"""my_monsters.py — 项目自带的怪物包（模板）。

复制这个文件到你的工程里，改造成你自己的怪物，然后用 --extra 挂进来：

    python <skill-dir>/forge/forge.py --extra ./my_monsters.py --out art

这样技能本体永远不动，每个工程各带各的怪物定义。

契约只有两条：
  1. 每个 designer() 返回 (img, mask, glow, glow_strength, glow_colour)
       img           (32,32,3) uint8，只在 mask 范围内有效
       mask          (32,32) bool，剪影
       glow          (32,32) bool 或 None，自发光像素（辉光只从这些像素扩散）
       glow_strength 0.0 ~ 1.0
       glow_colour   (r,g,b)
  2. 模块里必须有 register_monsters(bestiary)
"""
from __future__ import annotations

import numpy as np

import pixelforge as pf

ART = 32

# 六阶色带：暗 → 亮。阴影偏冷（蓝紫），高光偏暖（黄绿），中间四阶承担"材质"。
# 注意：`--variants fire,ice,...` 只重写这里列出的色带颜色。designer 里若还有
# 手调色（宝石、白色高光），那些像素换皮时保持原样——通常正是想要的；但如果你
# 希望某个材质也跟着换色，必须把它的色带加进 register_monsters 的 palettes。
POD = pf.ramp("#14251c", "#1d4230", "#2c6b46", "#429a5f", "#6cc478", "#b6ec96", "#f0ffd6")
SPORE = pf.ramp("#2a1030", "#6a1f5e", "#b0308c", "#e85cb8", "#ffa8de")


def spore_pod():
    """孢子囊：一颗会发光的囊体。用它当骨架，往上加眼睛/嘴/触须即可。"""
    w = h = ART

    # --- 形体：椭球 + 底部略微铺开 -------------------------------------
    body = pf.blob(w, h, 16, 18.0, 9.6, 10.4, wob=0.05, freq=3.0, seed=2.0,
                   squash_bottom=1.15)
    body |= pf.blob(w, h, 16, 26.0, 6.0, 3.0, wob=0.08, seed=5.0)

    # --- 打光：半球高度场 → 六阶色带 -----------------------------------
    img, _ = pf.shade(
        body, POD,
        light=(-0.5, -0.8, 0.5),   # 左上主光，跟整套素材保持一致
        k=1.0,                     # 斜率放大：越大越"球"
        gamma=1.0,
        ao=0.2,                    # 边缘自阴影
        roundness=1.3,             # >1 更黏/更圆，<1 更硬（石头）
        floor=0.2,                 # 环境光底噪：0 会让暗部压成死黑
    )
    mask = body.copy()

    # --- 自发光孢子核（辉光会从这里扩散）--------------------------------
    core = pf.ellipse(w, h, 16, 19.0, 3.4, 3.0) & mask
    img[core] = SPORE[3]
    img[pf.ellipse(w, h, 16, 19.0, 2.0, 1.7) & mask] = SPORE[4]

    # --- 表面小孢子 ------------------------------------------------------
    for cx, cy, r in ((10.5, 12.5, 1.3), (20.0, 14.0, 1.0), (14.0, 9.0, 0.9)):
        spot = pf.ellipse(w, h, cx, cy, r, r * 0.85) & mask
        img[spot] = POD[5]

    # --- 湿面高光 --------------------------------------------------------
    img[pf.ellipse(w, h, 10.2, 11.6, 1.5, 0.9) & mask] = POD[6]

    return img, mask, core, 0.7, (255, 130, 210)


def register_monsters(bestiary) -> None:
    bestiary.register(
        "spore_pod",
        spore_pod,
        palettes=(POD, SPORE),
        info={
            "zh": "孢子囊",
            "en": "Spore Pod",
            "material": "半透明囊体",
            "light": "左上 45° · 内部自发光",
            "traits": "孢子核 · 表面孢子 · 湿面高光",
        },
    )
