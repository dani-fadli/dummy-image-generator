from __future__ import annotations

import random

from PIL import Image, ImageDraw, ImageFilter

from .base import Renderer
from .gradient import GradientRenderer
from ..palettes import pick_palette


def _rounded_mask(size: tuple[int, int], radius: int) -> Image.Image:
    """A single-channel rounded-rectangle mask (255 inside, 0 outside)."""
    w, h = size
    radius = max(0, min(radius, w // 2, h // 2))
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
    return mask


class GlassRenderer(Renderer):
    """Glassmorphism: frosted translucent panels floating over a vivid blurred backdrop.

    The hallmark of the style is the *backdrop blur* seen through a panel, plus a
    subtle white tint, a thin light border, and a soft top highlight. We emulate the
    backdrop blur by blurring the region behind each panel and compositing it back.
    """

    name = "glass"

    def render(self, width: int, height: int, rng: random.Random) -> Image.Image:
        short = min(width, height)

        # 1) Vivid, colorful backdrop so the frosting has something to refract.
        base = GradientRenderer().render(width, height, rng).convert("RGBA")
        palette = pick_palette(rng, n=4)

        # Scatter a few bright, soft orbs to add depth behind the glass.
        orbs = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        odraw = ImageDraw.Draw(orbs, "RGBA")
        for _ in range(rng.randint(3, 5)):
            cx, cy = rng.randint(0, width), rng.randint(0, height)
            r = rng.randint(short // 5, short // 2)
            color = rng.choice(palette)
            odraw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(*color, 160))
        orbs = orbs.filter(ImageFilter.GaussianBlur(short // 6))
        canvas = Image.alpha_composite(base, orbs)

        # 2) Frosted glass panels.
        n_panels = rng.randint(1, 3)
        blur_radius = max(6, short // 28)
        for _ in range(n_panels):
            pw = rng.randint(int(width * 0.32), int(width * 0.6))
            ph = rng.randint(int(height * 0.28), int(height * 0.55))
            px = rng.randint(int(width * 0.05), max(int(width * 0.05) + 1, width - pw - int(width * 0.05)))
            py = rng.randint(int(height * 0.08), max(int(height * 0.08) + 1, height - ph - int(height * 0.08)))
            radius = max(12, short // 22)

            box = (px, py, px + pw, py + ph)
            mask = _rounded_mask((pw, ph), radius)

            # Backdrop blur: blur what's behind the panel and paste it back.
            region = canvas.crop(box).filter(ImageFilter.GaussianBlur(blur_radius))

            # White frosting tint over the blurred backdrop.
            tint = Image.new("RGBA", (pw, ph), (255, 255, 255, rng.randint(38, 70)))
            frosted = Image.alpha_composite(region, tint)

            # Soft inner top highlight for a glossy feel.
            hi = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
            ImageDraw.Draw(hi).rectangle([0, 0, pw, ph // 3], fill=(255, 255, 255, 26))
            hi = hi.filter(ImageFilter.GaussianBlur(ph // 8))
            frosted = Image.alpha_composite(frosted, hi)

            canvas.paste(frosted, box, mask)

            # Thin light border to define the glass edge.
            border = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            ImageDraw.Draw(border).rounded_rectangle(
                box, radius=radius, outline=(255, 255, 255, 130), width=max(1, short // 360)
            )
            canvas = Image.alpha_composite(canvas, border)

        return canvas.convert("RGB")
