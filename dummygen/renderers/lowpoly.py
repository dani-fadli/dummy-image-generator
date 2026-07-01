from __future__ import annotations

import random

from PIL import Image, ImageDraw

from .base import Renderer
from ..palettes import pick_palette, primary_bias_for, weighted_choice


class LowPolyRenderer(Renderer):
    name = "lowpoly"

    def render(
        self,
        width: int,
        height: int,
        rng: random.Random,
        base_color: tuple[int, int, int] | None = None,
        tone: str | None = None,
    ) -> Image.Image:
        palette = pick_palette(rng, n=3, base=base_color, tone=tone)
        bias = primary_bias_for(base_color, tone)
        img = Image.new("RGB", (width, height), palette[0])
        draw = ImageDraw.Draw(img)

        cols = rng.randint(6, 12)
        rows = max(3, round(cols * height / width))
        cw, ch = width / cols, height / rows
        jitter = min(cw, ch) * 0.45

        def pt(i: int, j: int) -> tuple[float, float]:
            x = i * cw + (0 if i in (0, cols) else rng.uniform(-jitter, jitter))
            y = j * ch + (0 if j in (0, rows) else rng.uniform(-jitter, jitter))
            return (x, y)

        grid = [[pt(i, j) for i in range(cols + 1)] for j in range(rows + 1)]
        for j in range(rows):
            for i in range(cols):
                a, b = grid[j][i], grid[j][i + 1]
                c, d = grid[j + 1][i], grid[j + 1][i + 1]
                col = weighted_choice(rng, palette, bias)
                shade = rng.randint(-20, 20)
                col = tuple(max(0, min(255, v + shade)) for v in col)
                draw.polygon([a, b, d], fill=col)
                draw.polygon([a, d, c], fill=col)
        return img
