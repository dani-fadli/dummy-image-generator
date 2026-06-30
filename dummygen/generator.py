"""Core API: pick a renderer, optionally overlay dimensions, save with size/dpi/format.

A future web UI can call generate()/generate_image() directly — no CLI dependency.
"""
from __future__ import annotations

import random
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .config import ImageConfig
from .renderers import RENDERERS, STYLES


def generate_image(
    config: ImageConfig,
    style: str | None = None,
    seed: int | None = None,
    label: bool = False,
) -> Image.Image:
    rng = random.Random(seed)
    chosen = style if (style and style != "random") else rng.choice(STYLES)
    if chosen not in RENDERERS:
        raise ValueError(f"Unknown style '{chosen}'. Available: {STYLES}")
    img = RENDERERS[chosen].render(config.width, config.height, rng)
    if label:
        _overlay_label(img, f"{config.width} x {config.height}")
    return img


def generate(
    config: ImageConfig,
    style: str | None = None,
    seed: int | None = None,
    label: bool = False,
) -> Path:
    img = generate_image(config, style=style, seed=seed, label=label)
    config.output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    ext = "jpg" if config.fmt == "jpeg" else config.fmt
    path = config.output_dir / f"dummy-{stamp}.{ext}"

    dpi = (config.dpi, config.dpi)
    if config.fmt in ("jpg", "jpeg"):
        img.convert("RGB").save(path, format="JPEG", quality=92, optimize=True, dpi=dpi)
    elif config.fmt == "webp":
        img.save(path, format="WEBP", quality=92, dpi=dpi)
    else:
        img.save(path, dpi=dpi)
    return path


def _overlay_label(img: Image.Image, text: str) -> None:
    draw = ImageDraw.Draw(img, "RGBA")
    size = max(16, img.width // 18)
    font = None
    for name in ("Arial.ttf", "Helvetica.ttf", "DejaVuSans.ttf"):
        try:
            font = ImageFont.truetype(name, size)
            break
        except OSError:
            continue
    if font is None:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x, y = (img.width - tw) / 2, (img.height - th) / 2
    pad = size // 3
    draw.rectangle(
        [x - pad, y - pad, x + tw + pad, y + th + pad],
        fill=(0, 0, 0, 90),
    )
    draw.text((x, y), text, font=font, fill=(255, 255, 255, 235))
