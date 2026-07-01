from __future__ import annotations

import random

from PIL import Image, ImageDraw, ImageFilter

from .base import Renderer
from .gradient import GradientRenderer
from ..palettes import pick_palette, primary_bias_for, weighted_choice


def _panel_mask(size: tuple[int, int], shape: str, radius: int) -> Image.Image:
    """A single-channel mask (255 inside, 0 outside) for the chosen panel shape."""
    w, h = size
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)
    if shape == "ellipse":
        draw.ellipse([0, 0, w - 1, h - 1], fill=255)
    elif shape == "circle":
        d = min(w, h)
        ox, oy = (w - d) // 2, (h - d) // 2
        draw.ellipse([ox, oy, ox + d - 1, oy + d - 1], fill=255)
    else:  # rounded rectangle
        radius = max(0, min(radius, w // 2, h // 2))
        draw.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
    return mask


def _panel_outline(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    shape: str,
    radius: int,
    outline,
    width: int,
) -> None:
    """Draw the thin light border matching the panel shape."""
    px, py, x2, y2 = box
    if shape == "ellipse":
        draw.ellipse(box, outline=outline, width=width)
    elif shape == "circle":
        d = min(x2 - px, y2 - py)
        ox = px + ((x2 - px) - d) // 2
        oy = py + ((y2 - py) - d) // 2
        draw.ellipse([ox, oy, ox + d, oy + d], outline=outline, width=width)
    else:
        draw.rounded_rectangle(box, radius=radius, outline=outline, width=width)


# Glass panel shapes; 'mixed' (default) chooses per-panel for variety.
# No ellipses: when a panel is round it must be a perfect circle.
GLASS_SHAPES = ("rounded", "circle")


class GlassRenderer(Renderer):
    """Glassmorphism: frosted translucent panels floating over a vivid blurred backdrop.

    The hallmark of the style is the *backdrop blur* seen through a panel, plus a
    subtle white tint, a thin light border, and a soft top highlight. We emulate the
    backdrop blur by blurring the region behind each panel and compositing it back.

    Panels are no longer all rectangles: each panel independently picks a rounded
    rectangle or a perfect circle so a single image can mix shapes.
    """

    name = "glass"

    def render(
        self,
        width: int,
        height: int,
        rng: random.Random,
        base_color: tuple[int, int, int] | None = None,
        tone: str | None = None,
    ) -> Image.Image:
        short = min(width, height)

        # 1) Vivid, colorful backdrop so the frosting has something to refract.
        base = GradientRenderer().render(width, height, rng, base_color, tone).convert("RGBA")
        palette = pick_palette(rng, n=4, base=base_color, tone=tone)
        bias = primary_bias_for(base_color, tone)

        # Scatter a few bright, soft orbs to add depth behind the glass.
        orbs = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        odraw = ImageDraw.Draw(orbs, "RGBA")
        for _ in range(rng.randint(3, 5)):
            cx, cy = rng.randint(0, width), rng.randint(0, height)
            r = rng.randint(short // 5, short // 2)
            color = weighted_choice(rng, palette, bias)
            odraw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(*color, 160))
        orbs = orbs.filter(ImageFilter.GaussianBlur(short // 6))
        canvas = Image.alpha_composite(base, orbs)

        # 2) Frosted glass panels, each with its own shape for a mixed composition.
        n_panels = rng.randint(2, 4)
        blur_radius = max(6, short // 28)
        for _ in range(n_panels):
            shape = rng.choice(GLASS_SHAPES)
            if shape == "circle":
                # Circles read best when roughly square.
                pw = ph = rng.randint(int(short * 0.28), int(short * 0.5))
            else:
                pw = rng.randint(int(width * 0.30), int(width * 0.6))
                ph = rng.randint(int(height * 0.26), int(height * 0.55))
            pw = min(pw, width - 2)
            ph = min(ph, height - 2)
            px = rng.randint(int(width * 0.04), max(int(width * 0.04) + 1, width - pw - int(width * 0.04)))
            py = rng.randint(int(height * 0.06), max(int(height * 0.06) + 1, height - ph - int(height * 0.06)))
            radius = max(12, short // 22)

            box = (px, py, px + pw, py + ph)
            mask = _panel_mask((pw, ph), shape, radius)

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

            # Thin light border to define the glass edge (matches the shape).
            border = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            _panel_outline(
                ImageDraw.Draw(border), box, shape, radius,
                outline=(255, 255, 255, 130), width=max(1, short // 360),
            )
            canvas = Image.alpha_composite(canvas, border)

        return canvas.convert("RGB")
