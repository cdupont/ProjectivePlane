# Manim Project

A [Manim](https://www.manim.community/) animation project.

## Requirements

- Python 3.10+
- [Manim Community Edition](https://docs.manim.community/en/stable/installation.html)

Install Manim:

```bash
pip install manim
```

## Project structure

- `main.py` — scene definitions
- `manim.cfg` — render configuration (frame rate, resolution, background, default scene)
- `media/` — rendered output (videos, images)

## Usage

Render the default scene:

```bash
manim -pql main.py DefaultTemplate
```

- `-p` previews the video after rendering
- `-ql` renders at low quality for fast iteration (use `-qh` for high quality)

Settings in `manim.cfg` (resolution, frame rate, background color) apply automatically when rendering.
