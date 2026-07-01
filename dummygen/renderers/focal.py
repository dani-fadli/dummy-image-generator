from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .base import Renderer
from .gradient import GradientRenderer
from ..palettes import pick_palette, primary_bias_for, weighted_choice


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


def _tone_fn(color):
    """Return a function that scales a base color by a brightness factor."""
    base = np.array(color, dtype=np.float32)

    def tone(f: float) -> tuple[int, int, int]:
        return tuple(int(c) for c in np.clip(base * f, 0, 255))

    return tone


def _shaded_cylinder(size: int, color, rng: random.Random) -> Image.Image:
    """An upright cylinder: a body with a horizontal light gradient + an elliptical top."""
    d = size
    img = Image.new("RGBA", (d, d), (0, 0, 0, 0))
    base = np.array(color, dtype=np.float32)

    body_w = d * 0.52
    cx = d / 2
    left = cx - body_w / 2
    top = d * 0.16
    bottom = d * 0.9
    ell_h = body_w * 0.32  # height of the top/bottom ellipse

    # Body: vertical strips shaded left->right like a curved surface.
    body = np.zeros((d, d, 4), dtype=np.uint8)
    xs = np.arange(d, dtype=np.float32)
    u = np.clip((xs - left) / body_w, 0.0, 1.0)  # 0..1 across the body
    shade = 0.45 + 0.55 * np.sin(np.pi * u)  # bright in the middle
    for x in range(int(left), int(left + body_w) + 1):
        if x < 0 or x >= d:
            continue
        col = np.clip(base * shade[x], 0, 255).astype(np.uint8)
        body[int(top):int(bottom), x, :3] = col
        body[int(top):int(bottom), x, 3] = 255
    img = Image.fromarray(body, "RGBA")

    draw = ImageDraw.Draw(img)
    tone = _tone_fn(color)
    # Bottom ellipse (slightly darker), then top ellipse (lightest).
    draw.ellipse([left, bottom - ell_h, left + body_w, bottom + ell_h],
                 fill=(*tone(0.7), 255))
    draw.ellipse([left, top - ell_h, left + body_w, top + ell_h],
                 fill=(*tone(1.05), 255))
    return img


def _shaded_cone(size: int, color, rng: random.Random) -> Image.Image:
    """A cone: a triangle body with a horizontal shade plus an elliptical base."""
    d = size
    img = Image.new("RGBA", (d, d), (0, 0, 0, 0))
    base = np.array(color, dtype=np.float32)

    apex = (d / 2, d * 0.12)
    base_w = d * 0.6
    cx = d / 2
    left = cx - base_w / 2
    base_y = d * 0.84
    ell_h = base_w * 0.16

    # Shade the cone by scanning rows and shading across its width.
    arr = np.zeros((d, d, 4), dtype=np.uint8)
    for y in range(int(apex[1]), int(base_y) + 1):
        t = (y - apex[1]) / (base_y - apex[1])  # 0 at apex, 1 at base
        half = (base_w / 2) * t
        x0, x1 = int(cx - half), int(cx + half)
        for x in range(max(0, x0), min(d, x1 + 1)):
            u = (x - (cx - half)) / (2 * half) if half > 0 else 0.5
            shade = 0.4 + 0.6 * np.sin(np.pi * np.clip(u, 0, 1))
            arr[y, x, :3] = np.clip(base * shade, 0, 255).astype(np.uint8)
            arr[y, x, 3] = 255
    img = Image.fromarray(arr, "RGBA")

    tone = _tone_fn(color)
    ImageDraw.Draw(img).ellipse(
        [left, base_y - ell_h, left + base_w, base_y + ell_h], fill=(*tone(0.65), 255)
    )
    return img


def _shaded_pyramid(size: int, color, rng: random.Random) -> Image.Image:
    """A pyramid: two visible triangular faces meeting at a vertical ridge."""
    d = size
    img = Image.new("RGBA", (d, d), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    tone = _tone_fn(color)

    apex = (d / 2, d * 0.12)
    fl = (d * 0.16, d * 0.74)   # front-left base
    fc = (d * 0.5, d * 0.88)    # front-center base (nearest)
    fr = (d * 0.84, d * 0.74)   # front-right base

    # Left face (lighter) and right face (darker) for a lit look.
    draw.polygon([apex, fl, fc], fill=(*tone(0.95), 255))
    draw.polygon([apex, fr, fc], fill=(*tone(0.6), 255))
    return img


def _shaded_capsule(size: int, color, rng: random.Random) -> Image.Image:
    """A vertical capsule (stadium/pill): rounded ends with a curved horizontal shade."""
    d = size
    base = np.array(color, dtype=np.float32)
    body_w = d * 0.42
    cx = d / 2
    left = int(cx - body_w / 2)
    right = int(cx + body_w / 2)
    top = int(d * 0.12)
    bottom = int(d * 0.88)
    radius = int(body_w / 2)

    # Build a mask for the capsule (rectangle + two end circles).
    mask = Image.new("L", (d, d), 0)
    md = ImageDraw.Draw(mask)
    md.rectangle([left, top + radius, right, bottom - radius], fill=255)
    md.ellipse([left, top, right, top + 2 * radius], fill=255)
    md.ellipse([left, bottom - 2 * radius, right, bottom], fill=255)

    # Horizontal curved shading across the body.
    xs = np.arange(d, dtype=np.float32)
    u = np.clip((xs - left) / body_w, 0.0, 1.0)
    shade = 0.45 + 0.55 * np.sin(np.pi * u)
    row = np.clip(base[None, :] * shade[:, None], 0, 255).astype(np.uint8)  # (d, 3)
    rgb = np.broadcast_to(row[None, :, :], (d, d, 3)).copy()
    arr = np.dstack([rgb, np.asarray(mask, dtype=np.uint8)])
    return Image.fromarray(arr, "RGBA")


# All focal shapes the renderer can choose from.
FOCAL_SHAPES = ("sphere", "cube", "ring", "cylinder", "cone", "pyramid", "capsule")

_SHAPE_FUNCS = {
    "sphere": _shaded_sphere,
    "cube": _shaded_cube,
    "ring": _shaded_ring,
    "cylinder": _shaded_cylinder,
    "cone": _shaded_cone,
    "pyramid": _shaded_pyramid,
    "capsule": _shaded_capsule,
}


class FocalRenderer(Renderer):
    """A single 3D-looking shape centered as a clear focal point over a soft backdrop.

    Great when you want a placeholder with an obvious subject rather than a fully
    colored canvas. Shapes: sphere, cube, ring, cylinder, cone, pyramid, capsule —
    each shaded with a light source and grounded with a soft drop shadow.
    """

    name = "focal"

    def render(
        self,
        width: int,
        height: int,
        rng: random.Random,
        base_color: tuple[int, int, int] | None = None,
        tone: str | None = None,
    ) -> Image.Image:
        short = min(width, height)
        palette = pick_palette(rng, n=4, base=base_color, tone=tone)

        # 1) Soft, low-contrast backdrop so the subject pops.
        backdrop = GradientRenderer().render(width, height, rng, base_color, tone).convert("RGBA")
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

        # 2) Build the focal shape. If a base color is set, make the subject that
        #    color so theming is unmistakable; otherwise pick from the palette.
        shape = rng.choice(FOCAL_SHAPES)
        size = int(short * rng.uniform(0.42, 0.58))
        color = base_color if base_color is not None else rng.choice(palette)
        sprite = _SHAPE_FUNCS[shape](size, color, rng)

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
