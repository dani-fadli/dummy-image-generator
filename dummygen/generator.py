"""Core API: pick a renderer, optionally overlay dimensions, save with size/dpi/format.

A future web UI can call generate()/generate_image() directly — no CLI dependency.
"""
from __future__ import annotations

import io
import random
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .config import LOSSY_FORMATS, ImageConfig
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
    img = RENDERERS[chosen].render(
        config.width, config.height, rng, config.base_color
    )
    if label:
        _overlay_label(img, f"{config.width} x {config.height}")
    if config.watermark:
        _overlay_watermark(img, config.watermark)
    return img


def encode_image(img: Image.Image, config: ImageConfig) -> bytes:
    """Encode a PIL image to bytes honoring format, DPI, and an optional size budget.

    For lossy formats (JPEG/WEBP) a target ``max_bytes`` triggers a quality search,
    then progressive downscaling if quality alone can't get under budget. Lossless
    formats can't be tuned by quality, so we downscale them when a budget is set.
    """
    fmt = config.fmt
    dpi = (config.dpi, config.dpi)

    def encode_at(image: Image.Image, quality: int) -> bytes:
        buf = io.BytesIO()
        if fmt in ("jpg", "jpeg"):
            image.convert("RGB").save(
                buf, format="JPEG", quality=quality, optimize=True, dpi=dpi
            )
        elif fmt == "webp":
            image.save(buf, format="WEBP", quality=quality, dpi=dpi)
        elif fmt == "tiff":
            image.save(buf, format="TIFF", dpi=dpi)
        elif fmt == "bmp":
            image.save(buf, format="BMP", dpi=dpi)
        else:
            image.save(buf, format="PNG", dpi=dpi)
        return buf.getvalue()

    if not config.max_bytes:
        return encode_at(img, 92)

    budget = config.max_bytes
    work = img

    # 1) For lossy formats, binary-search quality first (cheapest lever).
    if fmt in LOSSY_FORMATS:
        best = encode_at(work, 92)
        if len(best) <= budget:
            return best
        lo, hi = 10, 92
        best_under: bytes | None = None
        while lo <= hi:
            mid = (lo + hi) // 2
            data = encode_at(work, mid)
            if len(data) <= budget:
                best_under = data
                lo = mid + 1
            else:
                hi = mid - 1
        if best_under is not None:
            return best_under
        quality = 10
    else:
        quality = 92

    # 2) Still too big (or lossless): progressively downscale and retry.
    for _ in range(12):
        data = encode_at(work, quality)
        if len(data) <= budget:
            return data
        new_w = max(16, int(work.width * 0.85))
        new_h = max(16, int(work.height * 0.85))
        if (new_w, new_h) == work.size:
            break
        work = work.resize((new_w, new_h), Image.LANCZOS)

    # Couldn't get under budget; return the smallest attempt we have.
    return encode_at(work, quality)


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
    data = encode_image(img, config)
    path.write_bytes(data)
    return path


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for name in ("Arial.ttf", "Helvetica.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _overlay_label(img: Image.Image, text: str) -> None:
    draw = ImageDraw.Draw(img, "RGBA")
    size = max(16, img.width // 18)
    font = _load_font(size)

    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x, y = (img.width - tw) / 2, (img.height - th) / 2
    pad = size // 3
    draw.rectangle(
        [x - pad, y - pad, x + tw + pad, y + th + pad],
        fill=(0, 0, 0, 90),
    )
    draw.text((x, y), text, font=font, fill=(255, 255, 255, 235))


def _overlay_watermark(img: Image.Image, text: str) -> None:
    """Tile a faint, rotated watermark across the whole image.

    Distinct from ``--label`` (a single centered dimension badge): the watermark is
    a repeated, semi-transparent diagonal mark suited to branding/ownership.
    """
    base = img.convert("RGBA")
    size = max(14, img.width // 36)
    font = _load_font(size)

    # Render the text once onto a small tile, then rotate it.
    tmp = ImageDraw.Draw(base)
    bbox = tmp.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad = size
    tile = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile)
    # Subtle dark shadow + light text so it reads on any background.
    td.text((pad + 1, pad + 1), text, font=font, fill=(0, 0, 0, 55))
    td.text((pad, pad), text, font=font, fill=(255, 255, 255, 70))
    tile = tile.rotate(30, expand=True, resample=Image.BICUBIC)

    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    step_x = int(tile.width * 1.15)
    step_y = int(tile.height * 1.6)
    for y in range(-tile.height, base.height + tile.height, step_y):
        offset = (y // step_y % 2) * (step_x // 2)  # brick-stagger rows
        for x in range(-tile.width + offset, base.width + tile.width, step_x):
            layer.alpha_composite(tile, (x, y))

    merged = Image.alpha_composite(base, layer)
    # Write back into the original image object (preserve mode).
    if img.mode == "RGBA":
        img.paste(merged, (0, 0))
    else:
        img.paste(merged.convert(img.mode), (0, 0))
