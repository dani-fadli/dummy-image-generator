from __future__ import annotations

import random

from PIL import Image, ImageDraw, ImageFilter

from .base import Renderer
from .gradient import GradientRenderer
from ..palettes import pick_palette, primary_bias_for, weighted_choice


class BlobsRenderer(Renderer):
    name = "blobs"

    def render(
        self,
        width: int,
        height: int,
        rng: random.Random,
        base_color: tuple[int, int, int] | None = None,
        tone: str | None = None,
    ) -> Image.Image:
        base = GradientRenderer().render(width, height, rng, base_color, tone)
        palette = pick_palette(rng, n=4, base=base_color, tone=tone)
        bias = primary_bias_for(base_color, tone)

        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay, "RGBA")
        short = min(width, height)
        for _ in range(rng.randint(4, 7)):
            cx, cy = rng.randint(0, width), rng.randint(0, height)
            r = rng.randint(short // 6, short // 2)
            color = weighted_choice(rng, palette, bias)
            alpha = rng.randint(90, 170)
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(*color, alpha))

        overlay = overlay.filter(ImageFilter.GaussianBlur(short // 8))
        return Image.alpha_composite(base.convert("RGBA"), overlay).convert("RGB")
