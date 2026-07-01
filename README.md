# dummygen

**Stop shipping ugly gray placeholder boxes.** `dummygen` generates beautiful, varied, client-worthy placeholder images right from your terminal — mesh gradients, soft blurred blobs, low-poly fields, layered waves, frosted glass, and focal-light compositions, all driven by curated color palettes and color-theory harmonies.

Built on [Pillow](https://github.com/python-pillow/Pillow). No API keys. No network calls. No tracking. Just gorgeous dummies, instantly.

<p align="center">
  <img src="assets/gradient.png" width="32%" alt="gradient style" />
  <img src="assets/blobs.png" width="32%" alt="blobs style" />
  <img src="assets/lowpoly.png" width="32%" alt="low-poly style" />
</p>
<p align="center">
  <img src="assets/waves.png" width="32%" alt="waves style" />
  <img src="assets/glass.png" width="32%" alt="frosted glass style" />
  <img src="assets/focal.png" width="32%" alt="focal light style" />
</p>

## Why dummygen?

You know the drill. You're building a layout, a slide deck, a portfolio, a landing-page mockup — and you need images *now*. Your options are usually:

- **Solid gray rectangles** — instantly scream "unfinished."
- **Stock photo sites** — slow, repetitive, and you've seen that same smiling office worker a thousand times.
- **Random-pixel noise generators** — look like a broken TV.

`dummygen` gives you placeholders that are good enough to demo to a real client without apology. Every image is abstract (so it never fights your content for meaning) yet genuinely pleasant to look at.

- **Designed, not random.** Random RGB looks like mud. `dummygen` uses 12 hand-picked palettes plus an HSL harmony engine (analogous / complementary / triadic) so colors always look intentional.
- **Six distinct styles** so a wall of placeholders never looks monotonous.
- **Pixel-perfect sizing.** Presets from `sd` to `4k`, any aspect ratio, or an exact `WIDTHxHEIGHT`.
- **Every format you need:** PNG, JPG, WEBP, BMP, TIFF — with DPI metadata for print.
- **Reproducible.** Pass a `--seed` and get the exact same image every time.
- **Zero lock-in.** The render core is a plain function returning a `PIL.Image`; drop it into a web app, a build script, or a Jupyter notebook.

## Install

```bash
git clone https://github.com/dani-fadli/dummy-image-generator.git
cd dummy-image-generator
python3 -m pip install -e .
```

## Quick start

```bash
# One random-style 1920x1080 PNG into ./output
dummygen

# 4K ultrawide WEBP, frosted-glass style
dummygen --size 4k --aspect 21:9 --format webp --style glass

# Blue-themed focal composition, watermarked, kept under 200 KB
dummygen --style focal --base-color "#1e88e5" --watermark "© ACME" --max-size 200kb -f jpg

# Five square JPEGs with dimension labels, fully reproducible
dummygen -s 1080x1080 -f jpg -n 5 --seed 42 --label
```

That's it. Your images land in `./output` (or wherever `--output` points).

## Styles

| Style | Look |
|---|---|
| `gradient` | Smooth multi-stop mesh gradients |
| `blobs` | Soft, blurred organic color blobs |
| `lowpoly` | Triangulated low-poly color fields |
| `waves` | Layered flowing wave bands |
| `glass` | Frosted-glass / glassmorphism panels (mixed rounded rectangles & perfect circles) |
| `focal` | Soft focal light with a 3D subject (sphere, cube, ring, cylinder, cone, pyramid, capsule) |

Pass `--style random` (the default) to mix them up.

## Configuration

| Option | Flag | Default | Notes |
|---|---|---|---|
| Size | `--size`, `-s` | `fhd` | Long-edge preset (`sd/hd/fhd/qhd/4k`), an integer, or explicit `WIDTHxHEIGHT` |
| Aspect | `--aspect`, `-a` | `16:9` | Preset (`16:9 4:3 1:1 3:2 21:9 9:16 2:3`) or custom `W:H` (ignored if size is `WxH`) |
| Resolution (DPI) | `--dpi`, `-d` | `72` | Print metadata only; does not change pixel count |
| Format | `--format`, `-f` | `png` | `png jpg jpeg webp bmp tiff` |
| Output path | `--output`, `-o` | `./output` | Directory; created if missing |
| Style | `--style` | `random` | `gradient blobs lowpoly waves glass focal` or `random` |
| Base color | `--base-color`, `-c` | none | Theme/anchor color: a name (`blue`), hex (`#1e88e5` or `#f0a`), or `r,g,b`. Run `dummygen --list-colors` to see all names |
| Watermark | `--watermark`, `-w` | none | Tile a faint diagonal text watermark across the image |
| Max file size | `--max-size` | none | Best-effort target byte budget, e.g. `512kb`, `5mb` (JPEG/WEBP tune quality; others downscale) |
| Count | `--count`, `-n` | `1` | How many images to generate |
| Seed | `--seed` | none | Reproducible output |
| Label | `--label` | off | Overlay the `WxH` dimensions |

## Programmatic use

The rendering core is decoupled from the CLI, so you can call it directly from any Python code — a Flask/FastAPI endpoint, a static-site build step, a notebook:

```python
from dummygen import ImageConfig, generate, generate_image

cfg = ImageConfig.build(size="fhd", aspect="16:9", fmt="png", output="./output")

path = generate(cfg, style="gradient", seed=7)   # saves to disk, returns a Path
img = generate_image(cfg, style="waves")          # returns an in-memory PIL.Image
```

Because `generate_image()` returns a plain `PIL.Image`, wiring up a web UI later is trivial — no CLI dependency to untangle.

## A note on DPI vs. resolution

DPI is metadata telling a printer how to map pixels to inches; it does **not** add detail. Pixel dimensions (`--size` + `--aspect`, or `WxH`) control the actual detail. WEBP does not store a DPI tag, so `--dpi` is silently ignored for that format.

## Roadmap

- Web UI (the render core is already UI-agnostic)
- More styles and finer aesthetic tuning
- Batch manifests (generate a whole set from a config file)

Contributions and ideas welcome — open an issue or PR.

## License

MIT — use it anywhere, including commercial work.

---

If `dummygen` saved you from another gray box, **drop a star.** It genuinely helps. ⭐
