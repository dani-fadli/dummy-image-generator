from __future__ import annotations

import math
import random

from PIL import Image, ImageDraw

from .base import Renderer
from .gradient import GradientRenderer
from ..palettes import pick_palette, primary_bias_for, weighted_choice


class WavesRenderer(Renderer):
    name = "waves"

    def render(
        self,
        width: int,
        height: int,
        rng: random.Random,
        base_color: tuple[int, int, int] | None = None,
        tone: str | None = None,
    ) -> Image.Image:
        img = GradientRenderer().render(width, height, rng, base_color, tone).convert("RGBA")
        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay, "RGBA")
        palette = pick_palette(rng, n=4, base=base_color, tone=tone)
        bias = primary_bias_for(base_color, tone)

        layers = rng.randint(3, 5)
        step = max(1, width // 200)
        for k in range(layers):
            color = weighted_choice(rng, palette, bias)
            amp = rng.uniform(height * 0.04, height * 0.12)
            freq = rng.uniform(1.0, 3.0)
            phase = rng.uniform(0, math.tau)
            base_y = height * (k + 1) / (layers + 1)
            pts = [(0, height)]
            for x in range(0, width + 1, step):
                y = base_y + amp * math.sin(freq * math.tau * x / width + phase)
                pts.append((x, y))
            pts.append((width, height))
            draw.polygon(pts, fill=(*color, rng.randint(60, 120)))

        return Image.alpha_composite(img, overlay).convert("RGB")
