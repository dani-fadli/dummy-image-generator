from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .base import Renderer
from .gradient import GradientRenderer
from ..palettes import pick_palette


def _shaded_sphere(diameter: int, color, rng: random.Random) -> Image.Image:
    """A smooth-shaded 3D sphere with a specular highlight, on transparent bg."""
    d = diameter
    yy, xx = np.mgrid[0:d, 0:d].astype(np.float32)
    cx = cy = (d - 1) / 2.0
    r = d / 2.0
    nx = (xx - cx) / r
    ny = (yy - cy) / r
    inside = nx * nx + ny * ny <= 1.0
    nz = np.sqrt(np.clip(1.0 - nx * nx - ny * ny, 0.0, 1.0))

    # Light direction (upper-left), normalized.
    lx, ly, lz = -0.5, -0.6, 0.62
    norm = math.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / norm, ly / norm, lz / norm

    diffuse = np.clip(nx * lx + ny * ly + nz * lz, 0.0, 1.0)
    ambient = 0.28
    shade = ambient + (1.0 - ambient) * diffuse  # 0.28..1

    base = np.array(color, dtype=np.float32)
    rgb = shade[:, :, None] * base[None, None, :]

    # Specular highlight (Blinn-Phong-ish), tight and bright.
    spec = np.power(np.clip(diffuse, 0.0, 1.0), 24.0) * 200.0
    rgb += spec[:, :, None]
    rgb = np.clip(rgb, 0, 255)

    alpha = np.where(inside, 255, 0).astype(np.uint8)
    out = np.dstack([rgb.astype(np.uint8), alpha])
    return Image.fromarray(out, "RGBA")


def _shaded_cube(size: int, color, rng: random.Random) -> Image.Image:
    """A simple isometric rounded cube with three shaded faces."""
    d = size
    img = Image.new("RGBA", (d, d), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    base = np.array(color, dtype=np.float32)

    def tone(f: float) -> tuple[int, int, int]:
        return tuple(int(c) for c in np.clip(base * f, 0, 255))

    cx, cy = d / 2, d / 2
    s = d * 0.32  # half-width of the cube footprint
    top = cy - s * 0.95
    # Diamond top + two side faces (isometric look).
    p_top = (cx, top)
    p_left = (cx - s, top + s * 0.55)
    p_right = (cx + s, top + s * 0.55)
    p_bottom = (cx, top + s * 1.1)
    p_bl = (cx - s, top + s * 1.65)
    p_br = (cx + s, top + s * 1.65)
    p_bb = (cx, top + s * 2.2)

    # Top face (lightest), left face (mid), right face (darkest).
    draw.polygon([p_top, p_left, p_bottom, p_right], fill=(*tone(1.0), 255))
    draw.polygon([p_left, p_bottom, p_bb, p_bl], fill=(*tone(0.7), 255))
    draw.polygon([p_right, p_bottom, p_bb, p_br], fill=(*tone(0.5), 255))
    return img


def _shaded_ring(diameter: int, color, rng: random.Random) -> Image.Image:
    """A glossy torus/ring rendered with radial shading."""
    d = diameter
    img = _shaded_sphere(d, color, rng)
    # Punch a transparent hole in the middle to make it a ring.
    arr = np.asarray(img).copy()
    yy, xx = np.mgrid[0:d, 0:d].astype(np.float32)
    cx = cy = (d - 1) / 2.0
    rr = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    inner = rr < d * 0.22
    arr[inner, 3] = 0
    return Image.fromarray(arr, "RGBA")


class FocalRenderer(Renderer):
    """A single 3D-looking shape centered as a clear focal point over a soft backdrop.

    Great when you want a placeholder with an obvious subject rather than a fully
    colored canvas. Shapes: sphere, cube, ring — each shaded with a light source
    and grounded with a soft drop shadow.
    """

    name = "focal"

    def render(self, width: int, height: int, rng: random.Random) -> Image.Image:
        short = min(width, height)
        palette = pick_palette(rng, n=4)

        # 1) Soft, low-contrast backdrop so the subject pops.
        backdrop = GradientRenderer().render(width, height, rng).convert("RGBA")
        # Gentle vignette to draw the eye to the center.
        vignette = Image.new("L", (width, height), 0)
        vd = ImageDraw.Draw(vignette)
        vd.ellipse(
            [-width * 0.2, -height * 0.2, width * 1.2, height * 1.2], fill=255
        )
        vignette = vignette.filter(ImageFilter.GaussianBlur(short // 8))
        dark = Image.new("RGBA", (width, height), (0, 0, 0, 90))
        backdrop = Image.composite(
            backdrop, Image.alpha_composite(backdrop, dark), vignette
        )

        # 2) Build the focal shape.
        shape = rng.choice(["sphere", "cube", "ring"])
        size = int(short * rng.uniform(0.42, 0.58))
        color = rng.choice(palette)
        if shape == "sphere":
            sprite = _shaded_sphere(size, color, rng)
        elif shape == "cube":
            sprite = _shaded_cube(size, color, rng)
        else:
            sprite = _shaded_ring(size, color, rng)

        cx, cy = width // 2, height // 2
        ox, oy = cx - size // 2, cy - size // 2

        # 3) Soft drop shadow grounded beneath the shape.
        shadow_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        sh = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse(
            [size * 0.1, size * 0.78, size * 0.9, size * 1.02], fill=(0, 0, 0, 130)
        )
        shadow_layer.paste(sh, (ox, oy + int(size * 0.12)), sh)
        shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(short // 28))
        backdrop = Image.alpha_composite(backdrop, shadow_layer)

        # 4) Composite the subject.
        backdrop.paste(sprite, (ox, oy), sprite)
        return backdrop.convert("RGB")
