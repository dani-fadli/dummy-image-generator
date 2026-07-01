from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image

from .base import Renderer
from ..palettes import pick_palette, primary_bias_for, weighted_choice


def linear_gradient_array(width: int, height: int, colors, angle: float) -> np.ndarray:
    """Vectorized multi-stop linear gradient. Returns (H, W, 3) uint8 array.

    Kept for other renderers (blobs, waves) that use a simple gradient base.
    """
    dx, dy = math.cos(angle), math.sin(angle)
    xs = np.arange(width, dtype=np.float32)
    ys = np.arange(height, dtype=np.float32)
    proj = np.add.outer(ys * dy, xs * dx)  # (H, W)
    lo, hi = proj.min(), proj.max()
    span = (hi - lo) or 1.0
    t = (proj - lo) / span  # 0..1

    cols = np.array(colors, dtype=np.float32)  # (n, 3)
    n = len(cols)
    stops = np.linspace(0.0, 1.0, n)
    out = np.empty((height, width, 3), dtype=np.float32)
    for c in range(3):
        out[:, :, c] = np.interp(t, stops, cols[:, c])
    return np.clip(out, 0, 255).astype(np.uint8)


def mesh_gradient_array(
    width: int,
    height: int,
    colors,
    rng: random.Random,
    primary_bias: float = 0.0,
) -> np.ndarray:
    """Smooth multi-point mesh gradient (the modern 'SaaS hero' look).

    Scatters colored control points across the canvas and blends them with
    inverse-distance weighting on a downscaled grid, then upsamples. This gives
    organic, multi-directional color flow rather than a flat straight blend.
    When ``primary_bias`` > 0 the control points lean toward ``colors[0]`` so the
    primary color visibly dominates the field. Returns (H, W, 3) uint8 array.
    """
    # Work on a small grid for speed, then upscale smoothly.
    scale = max(1, int(max(width, height) / 256))
    gw = max(2, width // scale)
    gh = max(2, height // scale)

    # Control points: corners (for full coverage) + random interior points.
    n_interior = rng.randint(2, 4)
    pts = [
        (0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (1.0, 1.0),
    ]
    for _ in range(n_interior):
        pts.append((rng.uniform(0.15, 0.85), rng.uniform(0.15, 0.85)))

    palette = [tuple(c) for c in colors]
    pt_colors = np.array(
        [weighted_choice(rng, palette, primary_bias) for _ in pts], dtype=np.float32
    )

    gx = np.linspace(0.0, 1.0, gw, dtype=np.float32)
    gy = np.linspace(0.0, 1.0, gh, dtype=np.float32)
    grid_x, grid_y = np.meshgrid(gx, gy)  # (gh, gw)

    # Inverse-distance weighting with a soft power for smooth bleeding.
    power = 3.5
    eps = 1e-4
    acc = np.zeros((gh, gw, 3), dtype=np.float32)
    wsum = np.zeros((gh, gw), dtype=np.float32)
    for (px, py), col in zip(pts, pt_colors):
        d2 = (grid_x - px) ** 2 + (grid_y - py) ** 2
        w = 1.0 / (d2 + eps) ** (power / 2.0)
        wsum += w
        acc += w[:, :, None] * col[None, None, :]
    small = acc / wsum[:, :, None]

    # Upscale to full resolution with bicubic for a buttery blend.
    img = Image.fromarray(np.clip(small, 0, 255).astype(np.uint8), "RGB")
    img = img.resize((width, height), Image.BICUBIC)
    out = np.asarray(img, dtype=np.float32)

    # Subtle ordered noise to break up banding on large smooth areas.
    noise = (rng.random() * 0.0) + np.random.default_rng(
        rng.randrange(2**32)
    ).normal(0.0, 2.0, size=(height, width, 1)).astype(np.float32)
    out = np.clip(out + noise, 0, 255)
    return out.astype(np.uint8)


class GradientRenderer(Renderer):
    name = "gradient"

    def render(
        self,
        width: int,
        height: int,
        rng: random.Random,
        base_color: tuple[int, int, int] | None = None,
        tone: str | None = None,
    ) -> Image.Image:
        # Richer palettes (4 colors) give the mesh more to work with.
        colors = pick_palette(rng, n=4, base=base_color, tone=tone)
        bias = primary_bias_for(base_color, tone)
        arr = mesh_gradient_array(width, height, colors, rng, primary_bias=bias)
        return Image.fromarray(arr, "RGB")
