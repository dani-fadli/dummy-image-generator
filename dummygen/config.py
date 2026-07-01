"""Configuration: defaults, aspect-ratio presets, size/DPI resolution, validation."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .palettes import parse_color

# Common aspect-ratio presets -> (w, h) ratio
ASPECT_PRESETS: dict[str, tuple[int, int]] = {
    "16:9": (16, 9),
    "4:3": (4, 3),
    "1:1": (1, 1),
    "3:2": (3, 2),
    "21:9": (21, 9),
    "9:16": (9, 16),  # vertical / mobile
    "2:3": (2, 3),    # portrait
}

# Size presets keyed to the *longer* edge (pixels)
SIZE_PRESETS: dict[str, int] = {
    "sd": 854,
    "hd": 1280,
    "fhd": 1920,
    "qhd": 2560,
    "4k": 3840,
}

SUPPORTED_FORMATS = {"png", "jpg", "jpeg", "webp", "bmp", "tiff"}

# Formats whose encoded size we can practically tune toward a byte budget.
LOSSY_FORMATS = {"jpg", "jpeg", "webp"}


def parse_filesize(value: str) -> int:
    """Parse a human file-size string into bytes.

    Accepts plain bytes ('500000'), or units like '512kb', '5mb', '1.5 MiB'.
    Both decimal (kb/mb) and binary (kib/mib) suffixes are accepted; we treat
    'kb'/'mb'/'gb' as 1024-based for simplicity (the common developer mental model).
    """
    s = str(value).strip().lower().replace(" ", "")
    units = {
        "b": 1,
        "k": 1024, "kb": 1024, "kib": 1024,
        "m": 1024**2, "mb": 1024**2, "mib": 1024**2,
        "g": 1024**3, "gb": 1024**3, "gib": 1024**3,
    }
    num = s
    unit = "b"
    for suffix in ("kib", "mib", "gib", "kb", "mb", "gb", "k", "m", "g", "b"):
        if s.endswith(suffix):
            num = s[: -len(suffix)]
            unit = suffix
            break
    try:
        amount = float(num)
    except ValueError as e:
        raise ValueError(
            f"Invalid file size '{value}'. Use e.g. '512kb', '5mb', or a byte count."
        ) from e
    if amount <= 0:
        raise ValueError("File size must be positive.")
    return int(amount * units[unit])

DEFAULTS = {
    "size": "fhd",      # longer-edge preset, an int, or explicit "WxH"
    "aspect": "16:9",
    "dpi": 72,
    "fmt": "png",
    "output": "./output",
}


@dataclass
class ImageConfig:
    width: int
    height: int
    dpi: int = 72
    fmt: str = "png"
    output_dir: Path = field(default_factory=lambda: Path("./output"))
    base_color: tuple[int, int, int] | None = None
    watermark: str | None = None
    max_bytes: int | None = None

    @property
    def size(self) -> tuple[int, int]:
        return (self.width, self.height)

    @classmethod
    def build(
        cls,
        size: str | None = None,
        aspect: str | None = None,
        dpi: int | None = None,
        fmt: str | None = None,
        output: str | None = None,
        base_color: str | None = None,
        watermark: str | None = None,
        max_size: str | None = None,
    ) -> "ImageConfig":
        size = size or DEFAULTS["size"]
        aspect = aspect or DEFAULTS["aspect"]
        dpi = dpi if dpi is not None else DEFAULTS["dpi"]
        fmt = (fmt or DEFAULTS["fmt"]).lower().lstrip(".")
        output = output or DEFAULTS["output"]

        if fmt not in SUPPORTED_FORMATS:
            raise ValueError(
                f"Unsupported format '{fmt}'. Choose from: {sorted(SUPPORTED_FORMATS)}"
            )
        if dpi <= 0:
            raise ValueError("DPI must be a positive integer.")

        rgb: tuple[int, int, int] | None = None
        if base_color:
            rgb = parse_color(base_color)

        max_bytes = parse_filesize(max_size) if max_size else None

        width, height = cls._resolve_dimensions(str(size), str(aspect))
        return cls(
            width, height, dpi, fmt, Path(output),
            base_color=rgb,
            watermark=(watermark or None),
            max_bytes=max_bytes,
        )

    @staticmethod
    def _resolve_dimensions(size: str, aspect: str) -> tuple[int, int]:
        # Explicit "WxH" wins and ignores aspect.
        if "x" in size.lower():
            try:
                w_s, h_s = size.lower().split("x")
                w, h = int(w_s), int(h_s)
            except ValueError as e:
                raise ValueError(
                    f"Invalid explicit size '{size}', expected 'WIDTHxHEIGHT'."
                ) from e
            if w <= 0 or h <= 0:
                raise ValueError("Width and height must be positive.")
            return w, h

        # Otherwise: longer-edge from preset/int + aspect ratio.
        long_edge = SIZE_PRESETS.get(size.lower())
        if long_edge is None:
            try:
                long_edge = int(size)
            except ValueError as e:
                raise ValueError(
                    f"Invalid size '{size}'. Use a preset {sorted(SIZE_PRESETS)}, "
                    f"an integer long-edge, or 'WIDTHxHEIGHT'."
                ) from e
        if long_edge <= 0:
            raise ValueError("Size must be positive.")

        if aspect in ASPECT_PRESETS:
            aw, ah = ASPECT_PRESETS[aspect]
        elif ":" in aspect:
            try:
                aw, ah = (int(p) for p in aspect.split(":"))
            except ValueError as e:
                raise ValueError(f"Invalid aspect '{aspect}', expected 'W:H'.") from e
            if aw <= 0 or ah <= 0:
                raise ValueError("Aspect components must be positive.")
        else:
            raise ValueError(
                f"Invalid aspect '{aspect}'. Presets: {sorted(ASPECT_PRESETS)} or 'W:H'."
            )

        if aw >= ah:  # landscape or square -> width is the long edge
            width = long_edge
            height = round(long_edge * ah / aw)
        else:  # portrait -> height is the long edge
            height = long_edge
            width = round(long_edge * aw / ah)
        return width, height
