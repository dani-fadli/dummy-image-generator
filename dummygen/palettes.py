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


# A small set of common color names -> hex, so users can pass --base-color blue.
NAMED_COLORS: dict[str, str] = {
    "red": "#e53935",
    "pink": "#d81b60",
    "purple": "#8e24aa",
    "violet": "#7c4dff",
    "indigo": "#3949ab",
    "blue": "#1e88e5",
    "sky": "#039be5",
    "cyan": "#00acc1",
    "teal": "#00897b",
    "green": "#43a047",
    "lime": "#7cb342",
    "yellow": "#fdd835",
    "amber": "#ffb300",
    "orange": "#fb8c00",
    "coral": "#ff7043",
    "brown": "#6d4c41",
    "gray": "#757575",
    "grey": "#757575",
    "slate": "#546e7a",
    "black": "#212121",
    "white": "#fafafa",
}


def _hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    if len(h) == 3:  # short form like #f0a
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        raise ValueError(f"Invalid hex color '#{h}', expected 3 or 6 hex digits.")
    try:
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    except ValueError as e:
        raise ValueError(f"Invalid hex color '#{h}'.") from e


def parse_color(value: str) -> tuple[int, int, int]:
    """Parse a user-supplied color: a name, '#rgb', '#rrggbb', or 'r,g,b'."""
    v = value.strip().lower()
    if v in NAMED_COLORS:
        return _hex_to_rgb(NAMED_COLORS[v])
    if v.startswith("#") or all(c in "0123456789abcdef" for c in v):
        return _hex_to_rgb(v)
    if "," in v:
        parts = [p.strip() for p in v.split(",")]
        if len(parts) == 3:
            try:
                rgb = tuple(int(p) for p in parts)
            except ValueError as e:
                raise ValueError(f"Invalid RGB color '{value}'.") from e
            if all(0 <= c <= 255 for c in rgb):
                return rgb  # type: ignore[return-value]
            raise ValueError("RGB components must be 0-255.")
    raise ValueError(
        f"Unrecognized color '{value}'. Use a name {sorted(NAMED_COLORS)}, "
        f"a hex string like '#1e88e5', or 'r,g,b'."
    )


def _rgb_to_hls(rgb: tuple[int, int, int]) -> tuple[float, float, float]:
    r, g, b = (c / 255.0 for c in rgb)
    return colorsys.rgb_to_hls(r, g, b)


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


def pick_palette(
    rng: random.Random,
    n: int = 3,
    base: tuple[int, int, int] | None = None,
    tone: str | None = None,
) -> list[tuple[int, int, int]]:
    """Pick a palette, with the *primary* color first.

    - If a ``base`` color and/or a ``tone`` is supplied, the palette is built so the
      primary (index 0) anchors the image (see :func:`build_palette`).
    - Otherwise it's a 50/50 mix between a curated palette and a generated harmony.

    Renderers should treat index 0 as the dominant color (see :func:`weighted_choice`).
    """
    if base is not None or tone is not None:
        return build_palette(rng, n=n, base=base, tone=tone)
    if rng.random() < 0.5:
        pal = [_hex_to_rgb(c) for c in rng.choice(CURATED)]
        while len(pal) < n:
            pal.append(pal[-1])
        return pal[:n]
    return generate_harmony(rng, n)


# --- Tones ------------------------------------------------------------------
#
# A "tone" shapes the overall mood of a palette: which hue family it lives in,
# how saturated/light it is, and how companion colors relate to the primary.
# Schemes here deliberately keep the primary hue dominant (analogous / mono /
# duotone) so a chosen base color stays the star rather than getting drowned out
# by a complementary opposite.
#
# Each spec: scheme, optional hue family (lo, hi) in [0,1) turns of the color
# wheel (used only when no explicit base color is given), saturation range, and
# lightness band for companions.
TONE_SPECS: dict[str, dict] = {
    "warm":       {"scheme": "analogous", "hue": (0.95, 1.13), "sat": (0.60, 0.85), "light": (0.40, 0.70)},
    "cool":       {"scheme": "analogous", "hue": (0.45, 0.72), "sat": (0.50, 0.80), "light": (0.40, 0.70)},
    "earth":      {"scheme": "analogous", "hue": (0.04, 0.12), "sat": (0.28, 0.50), "light": (0.32, 0.60)},
    "neutral":    {"scheme": "analogous", "hue": None,         "sat": (0.06, 0.20), "light": (0.45, 0.78)},
    "monochrome": {"scheme": "mono",      "hue": None,         "sat": (0.35, 0.70), "light": (0.28, 0.82)},
    "duotone":    {"scheme": "duotone",   "hue": None,         "sat": (0.55, 0.85), "light": (0.40, 0.72)},
    "pastel":     {"scheme": "analogous", "hue": None,         "sat": (0.25, 0.45), "light": (0.72, 0.88)},
    "vibrant":    {"scheme": "analogous", "hue": None,         "sat": (0.80, 1.00), "light": (0.45, 0.62)},
}

def build_palette(
    rng: random.Random,
    n: int = 3,
    base: tuple[int, int, int] | None = None,
    tone: str | None = None,
) -> list[tuple[int, int, int]]:
    """Build a palette anchored on a primary color and/or a tone.

    The primary swatch is index 0. When ``base`` is given it is preserved
    *exactly* as the primary, so the user's chosen color stays true; companions
    are derived around it. The ``tone`` controls the hue family (when no base is
    given), saturation, lightness band, and how companions relate to the primary.
    """
    spec = TONE_SPECS.get(tone) if tone else None

    # Primary hue: from the base color if given, else from the tone's hue family,
    # else a random hue.
    if base is not None:
        h0, _bl, bs = _rgb_to_hls(base)
    else:
        h0, _bl, bs = None, None, None

    if h0 is None:
        if spec and spec["hue"] is not None:
            lo, hi = spec["hue"]
            h0 = rng.uniform(lo, hi) % 1.0
        else:
            h0 = rng.random()

    # Saturation: tone wins; else keep the base's saturation (clamped); else default.
    if spec:
        sat = rng.uniform(*spec["sat"])
    elif bs is not None:
        sat = max(bs, 0.25)
    else:
        sat = rng.uniform(0.55, 0.85)

    light_lo, light_hi = spec["light"] if spec else (0.35, 0.70)
    scheme = spec["scheme"] if spec else rng.choice(["analogous", "complementary", "triadic"])

    # Hue offsets per scheme. All keep index 0 on the primary hue.
    if scheme == "mono":
        offsets = [0.0] * n
    elif scheme == "duotone":
        second = rng.uniform(0.42, 0.58)  # near-complementary partner hue
        offsets = [0.0 if i % 2 == 0 else second for i in range(n)]
    elif scheme == "analogous":
        offsets = [0.0, 0.07, -0.07, 0.14, -0.14][:n]
    elif scheme == "complementary":
        offsets = [0.0, 0.5, 0.06, 0.56][:n]
    else:  # triadic
        offsets = [0.0, 1 / 3, 2 / 3, 0.06][:n]
    # Pad if n is larger than the offset table.
    while len(offsets) < n:
        offsets.append(rng.uniform(-0.12, 0.12))

    colors: list[tuple[int, int, int]] = []
    denom = max(1, n - 1)
    for i in range(n):
        if i == 0 and base is not None:
            colors.append(base)  # exact user color stays the primary
            continue
        hue = (h0 + offsets[i]) % 1.0
        # Spread lightness across the band for depth, with a little jitter.
        light = light_lo + (light_hi - light_lo) * (i / denom)
        light = min(0.94, max(0.10, light + rng.uniform(-0.05, 0.05)))
        colors.append(_hls_to_rgb(hue, light, sat))
    return colors[:n]


# How strongly renderers lean on the primary color when a base/tone is set.
# ~0.55 makes the primary clearly dominant while still letting companions show.
PRIMARY_BIAS = 0.55


def primary_bias_for(
    base: tuple[int, int, int] | None, tone: str | None
) -> float:
    """Bias to use for :func:`weighted_choice`: lean on the primary only when the
    user has expressed an intent via a base color or a tone; otherwise stay uniform.
    """
    return PRIMARY_BIAS if (base is not None or tone is not None) else 0.0


def weighted_choice(
    rng: random.Random,
    palette: list[tuple[int, int, int]],
    primary_bias: float = 0.0,
) -> tuple[int, int, int]:
    """Pick a color from ``palette``, optionally favoring the primary (index 0).

    ``primary_bias`` is the probability of returning the primary color directly;
    the remainder is spread uniformly over the companion colors. A bias of ``0``
    (the default) is a plain uniform pick, preserving the original look when no
    base color or tone is in play.
    """
    if len(palette) <= 1 or primary_bias <= 0.0:
        return palette[rng.randrange(len(palette))]
    if rng.random() < primary_bias:
        return palette[0]
    return palette[rng.randrange(1, len(palette))]
