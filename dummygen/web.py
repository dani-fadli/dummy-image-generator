"""HTTP layer for dummygen.

Wraps the UI-agnostic render core (`generate_image`) in a FastAPI app and streams
the encoded image straight from memory — nothing is written to disk. This makes the
service stateless and safe to run behind any number of workers / containers.

Run locally:
    uvicorn dummygen.web:app --reload

Run in production:
    gunicorn dummygen.web:app -k uvicorn.workers.UvicornWorker -b 0.0.0.0:8000
"""
from __future__ import annotations

import io
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.responses import HTMLResponse, StreamingResponse

from .config import (
    ASPECT_PRESETS,
    SIZE_PRESETS,
    SUPPORTED_FORMATS,
    ImageConfig,
)
from .generator import encode_image, generate_image
from .renderers import STYLES

# Guardrail: cap pixel area so a public endpoint can't be used to exhaust memory.
MAX_PIXELS = 8192 * 8192  # ~67MP; one 4K image is ~8MP, so this is generous.

_MEDIA_TYPES = {
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
    "bmp": "image/bmp",
    "tiff": "image/tiff",
}

app = FastAPI(
    title="dummygen",
    description="Generate client-worthy abstract placeholder images over HTTP.",
    version="0.1.0",
)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/meta")
def meta() -> dict[str, object]:
    """Expose the valid option values so a frontend can build a form."""
    return {
        "styles": STYLES,
        "sizes": list(SIZE_PRESETS),
        "aspects": list(ASPECT_PRESETS),
        "formats": sorted(SUPPORTED_FORMATS),
        "max_pixels": MAX_PIXELS,
    }


@app.get("/image")
def image(
    size: str = Query("fhd", description=f"Preset {list(SIZE_PRESETS)}, an int, or WIDTHxHEIGHT."),
    aspect: str = Query("16:9", description=f"Preset {list(ASPECT_PRESETS)} or W:H."),
    fmt: str = Query("png", alias="format", description=f"One of {sorted(SUPPORTED_FORMATS)}."),
    style: str = Query("random", description=f"One of {STYLES} or 'random'."),
    dpi: int = Query(72, ge=1, le=2400, description="DPI metadata (print hint)."),
    seed: Optional[int] = Query(None, description="Seed for reproducible output."),
    label: bool = Query(False, description="Overlay the WxH dimensions."),
    base_color: Optional[str] = Query(
        None, description="Theme color: a name, hex (#1e88e5), or 'r,g,b'."
    ),
    watermark: Optional[str] = Query(None, description="Tile a faint diagonal text watermark."),
    max_size: Optional[str] = Query(
        None, description="Target max file size, e.g. '512kb' or '5mb' (best-effort)."
    ),
    download: bool = Query(False, description="Send as an attachment instead of inline."),
) -> Response:
    """Generate a single image and stream it back."""
    try:
        config = ImageConfig.build(
            size=size, aspect=aspect, dpi=dpi, fmt=fmt,
            base_color=base_color, watermark=watermark, max_size=max_size,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if config.width * config.height > MAX_PIXELS:
        raise HTTPException(
            status_code=400,
            detail=f"Requested image too large ({config.width}x{config.height}). "
            f"Max {MAX_PIXELS} pixels.",
        )

    try:
        img = generate_image(config, style=style, seed=seed, label=label)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    data = encode_image(img, config)
    ext = "jpg" if config.fmt == "jpeg" else config.fmt
    media_type = _MEDIA_TYPES.get(config.fmt, "application/octet-stream")

    headers = {"Cache-Control": "no-store"}
    if download:
        headers["Content-Disposition"] = f'attachment; filename="dummy.{ext}"'

    return StreamingResponse(io.BytesIO(data), media_type=media_type, headers=headers)


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    """Minimal landing page with a live preview."""
    styles = "".join(f'<option value="{s}">{s}</option>' for s in ["random", *STYLES])
    sizes = "".join(f'<option value="{s}">{s}</option>' for s in SIZE_PRESETS)
    aspects = "".join(f'<option value="{a}">{a}</option>' for a in ASPECT_PRESETS)
    formats = "".join(f'<option value="{f}">{f}</option>' for f in sorted(SUPPORTED_FORMATS))
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>dummygen</title>
<style>
  body {{ font-family: system-ui, sans-serif; margin: 0; background: #0f1115; color: #e8eaed; }}
  header {{ padding: 1.5rem 2rem; }}
  h1 {{ margin: 0 0 .25rem; font-size: 1.5rem; }}
  .sub {{ color: #9aa0a6; font-size: .9rem; }}
  form {{ display: flex; flex-wrap: wrap; gap: .75rem; padding: 0 2rem 1rem; align-items: end; }}
  label {{ display: flex; flex-direction: column; font-size: .75rem; color: #9aa0a6; gap: .25rem; }}
  select, button {{ padding: .5rem .6rem; border-radius: .5rem; border: 1px solid #2a2f3a;
    background: #1b1f27; color: #e8eaed; font-size: .9rem; }}
  input {{ padding: .5rem .6rem; border-radius: .5rem; border: 1px solid #2a2f3a;
    background: #1b1f27; color: #e8eaed; font-size: .9rem; }}
  button {{ cursor: pointer; background: #3b82f6; border: none; font-weight: 600; }}
  .stage {{ padding: 0 2rem 2rem; }}
  img {{ max-width: 100%; border-radius: .75rem; border: 1px solid #2a2f3a; }}
</style>
</head>
<body>
<header>
  <h1>dummygen</h1>
  <div class="sub">Client-worthy abstract placeholder images, on demand.</div>
</header>
<form onsubmit="event.preventDefault(); render();">
  <label>style<select id="style">{styles}</select></label>
  <label>size<select id="size">{sizes}</select></label>
  <label>aspect<select id="aspect">{aspects}</select></label>
  <label>format<select id="format">{formats}</select></label>
  <label>base color<input id="base_color" type="text" placeholder="blue or #1e88e5" /></label>
  <label>watermark<input id="watermark" type="text" placeholder="© ACME" /></label>
  <label>max size<input id="max_size" type="text" placeholder="512kb" /></label>
  <button type="submit">Generate</button>
</form>
<div class="stage"><img id="preview" alt="preview" /></div>
<script>
  function render() {{
    const params = {{
      style: document.getElementById('style').value,
      size: document.getElementById('size').value,
      aspect: document.getElementById('aspect').value,
      format: document.getElementById('format').value,
      _: Date.now(),
    }};
    const base = document.getElementById('base_color').value.trim();
    const wm = document.getElementById('watermark').value.trim();
    const ms = document.getElementById('max_size').value.trim();
    if (base) params.base_color = base;
    if (wm) params.watermark = wm;
    if (ms) params.max_size = ms;
    const q = new URLSearchParams(params);
    document.getElementById('preview').src = '/image?' + q.toString();
  }}
  render();
</script>
</body>
</html>"""
