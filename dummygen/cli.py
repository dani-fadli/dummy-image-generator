from __future__ import annotations

import typer

from .config import ASPECT_PRESETS, SIZE_PRESETS, SUPPORTED_FORMATS, ImageConfig
from .generator import generate
from .palettes import NAMED_COLORS
from .renderers import STYLES

app = typer.Typer(add_completion=False, help="Immersive dummy image generator.")


def _show_colors(value: bool) -> None:
    """Eager callback for --list-colors: print named colors and exit."""
    if not value:
        return
    typer.secho("Named colors (use with --base-color/-c):\n", bold=True)
    width = max(len(name) for name in NAMED_COLORS)
    for name, hex_code in NAMED_COLORS.items():
        typer.echo(f"  {name.ljust(width)}  {hex_code}")
    typer.echo(
        "\nYou can also pass any hex (#1e88e5 / #f0a) or 'r,g,b' (e.g. 30,136,229)."
    )
    raise typer.Exit(0)


@app.command()
def main(
    size: str = typer.Option(
        "fhd", "--size", "-s",
        help=f"Long-edge preset {list(SIZE_PRESETS)}, an integer, or WIDTHxHEIGHT.",
    ),
    aspect: str = typer.Option(
        "16:9", "--aspect", "-a",
        help=f"Aspect preset {list(ASPECT_PRESETS)} or custom W:H (ignored if size is WxH).",
    ),
    dpi: int = typer.Option(72, "--dpi", "-d", help="DPI metadata (print hint)."),
    fmt: str = typer.Option(
        "png", "--format", "-f", help=f"Output format {sorted(SUPPORTED_FORMATS)}."
    ),
    output: str = typer.Option("./output", "--output", "-o", help="Output directory."),
    style: str = typer.Option(
        "random", "--style", help=f"Style {STYLES} or 'random'."
    ),
    count: int = typer.Option(1, "--count", "-n", min=1, help="How many images to generate."),
    seed: int = typer.Option(None, "--seed", help="Seed for reproducible output."),
    label: bool = typer.Option(False, "--label", help="Overlay the WxH dimensions."),
    base_color: str = typer.Option(
        None, "--base-color", "-c",
        help="Theme color: a name (blue), hex (#1e88e5 / #f0a), or 'r,g,b'. "
             "See --list-colors for available names.",
    ),
    list_colors: bool = typer.Option(
        False, "--list-colors",
        help="List the available named colors and exit.",
        callback=_show_colors, is_eager=True,
    ),
    watermark: str = typer.Option(
        None, "--watermark", "-w", help="Tile a faint diagonal text watermark."
    ),
    max_size: str = typer.Option(
        None, "--max-size",
        help="Target max file size, e.g. '512kb' or '5mb' (best-effort; JPEG/WEBP work best).",
    ),
) -> None:
    """Generate one or more client-worthy abstract placeholder images."""
    try:
        config = ImageConfig.build(
            size=size, aspect=aspect, dpi=dpi, fmt=fmt, output=output,
            base_color=base_color, watermark=watermark, max_size=max_size,
        )
    except ValueError as e:
        typer.secho(f"Config error: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(1)

    extras = []
    if config.base_color:
        extras.append(f"base={config.base_color}")
    if config.watermark:
        extras.append("watermark")
    if config.max_bytes:
        extras.append(f"max<={max_size}")
    extra_str = (", " + ", ".join(extras)) if extras else ""

    typer.echo(
        f"Generating {count} image(s) @ {config.width}x{config.height} "
        f"({config.fmt}, {config.dpi} DPI, style={style}{extra_str})"
    )
    for i in range(count):
        s = (seed + i) if seed is not None else None
        path = generate(config, style=style, seed=s, label=label)
        size_kb = path.stat().st_size / 1024
        typer.secho(f"  OK  {path}  ({size_kb:.0f} KB)", fg=typer.colors.GREEN)


if __name__ == "__main__":
    app()
