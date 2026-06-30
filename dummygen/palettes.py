"""Curated harmonious palettes + HSL harmony generator.

Random RGB looks like mud; constrained palettes look designed.
"""
from __future__ import annotations

import colorsys
import random

# Hand-picked, client-safe palettes (hex).
CURATED: list[list[str]] = [
    ["#0f2027", "#203a43", "#2c5364"],  # deep teal night
    ["#654ea3", "#eaafc8"],             # violet rose
    ["#f7971e", "#ffd200"],             # sunrise gold
    ["#1d976c", "#93f9b9"],             # emerald
    ["#373b44", "#4286f4"],             # steel blue
    ["#ff5f6d", "#ffc371"],             # coral peach
    ["#4568dc", "#b06ab3"],             # indigo orchid
    ["#11998e", "#38ef7d"],             # mint
    ["#ee0979", "#ff6a00"],             # magenta orange
    ["#2193b0", "#6dd5ed"],             # sky
    ["#cc2b5e", "#753a88"],             # plum
    ["#42275a", "#734b6d"],             # muted purple
]


def _hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _hls_to_rgb(h: float, l: float, s: float) -> tuple[int, int, int]:
    r, g, b = colorsys.hls_to_rgb(h % 1.0, l, s)
    return (round(r * 255), round(g * 255), round(b * 255))


def generate_harmony(rng: random.Random, n: int = 3) -> list[tuple[int, int, int]]:
    """Generate an HSL-based harmonious palette.

    Picks a base hue, then spaces additional hues by analogous, complementary,
    or triadic offsets, keeping saturation/lightness in a pleasant band.
    """
    base_h = rng.random()
    scheme = rng.choice(["analogous", "complementary", "triadic"])
    if scheme == "analogous":
        offsets = [0.0, 0.08, -0.08, 0.16]
    elif scheme == "complementary":
        offsets = [0.0, 0.5, 0.08, 0.58]
    else:  # triadic
        offsets = [0.0, 1 / 3, 2 / 3, 0.08]
    offsets = offsets[:n]

    sat = rng.uniform(0.55, 0.85)
    light_lo, light_hi = 0.35, 0.7
    colors: list[tuple[int, int, int]] = []
    denom = max(1, len(offsets) - 1)
    for i, off in enumerate(offsets):
        h = (base_h + off) % 1.0
        l = light_lo + (light_hi - light_lo) * (i / denom)
        colors.append(_hls_to_rgb(h, l, sat))
    return colors


def pick_palette(rng: random.Random, n: int = 3) -> list[tuple[int, int, int]]:
    """50/50 between a curated palette and a generated harmony."""
    if rng.random() < 0.5:
        pal = [_hex_to_rgb(c) for c in rng.choice(CURATED)]
        while len(pal) < n:
            pal.append(pal[-1])
        return pal[:n]
    return generate_harmony(rng, n)
