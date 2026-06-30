from __future__ import annotations

import typer

from .config import ASPECT_PRESETS, SIZE_PRESETS, SUPPORTED_FORMATS, ImageConfig
from .generator import generate
from .renderers import STYLES

app = typer.Typer(add_completion=False, help="Immersive dummy image generator.")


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
) -> None:
    """Generate one or more client-worthy abstract placeholder images."""
    try:
        config = ImageConfig.build(size=size, aspect=aspect, dpi=dpi, fmt=fmt, output=output)
    except ValueError as e:
        typer.secho(f"Config error: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(1)

    typer.echo(
        f"Generating {count} image(s) @ {config.width}x{config.height} "
        f"({config.fmt}, {config.dpi} DPI, style={style})"
    )
    for i in range(count):
        s = (seed + i) if seed is not None else None
        path = generate(config, style=style, seed=s, label=label)
        typer.secho(f"  OK  {path}", fg=typer.colors.GREEN)


if __name__ == "__main__":
    app()
