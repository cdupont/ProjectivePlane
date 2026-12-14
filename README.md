# Projective plane explorer

An interactive [Manim](https://www.manim.community/) app to explore the
finite projective plane of order n (n prime, 5 by default).

The plane is drawn as an n×n grid of points plus an arc of n+1 points at
infinity. Each point has its own icon, which follows it when the plane is
transformed. You can select points, show lines, and roll, shear, transpose
or projectively swap the plane to see how its structure behaves.

## Requirements

- Python 3.10+
- [Manim Community Edition](https://docs.manim.community/en/stable/installation.html) 0.19
- IPython, to keep the interactive window open
- pytest, to run the tests (fontTools is optional: one test checks the
  icons against the font with it)
- The DejaVu Sans font, which draws every icon

```bash
pip install manim ipython pytest fonttools
```

## Usage

Open the interactive window:

```bash
manim --renderer=opengl -p app.py PlaneExplorer
```

Choose another order with `PLANE_ORDER` (a prime from 2 to 7):

```bash
PLANE_ORDER=7 manim --renderer=opengl -p app.py PlaneExplorer
```

Press `q`, or type `exit` in the terminal, to close it.

### Keys

| Key | Action |
|---|---|
| click | Select a point and show every line through it; click it again, or empty space, to clear |
| `1` … `n+1` | Select a point at infinity, numbered from the top of the arc down, as clicking it does |
| Shift | With a click or a number key, add a point to the selection, or take it out |
| `r` | Roll: the top row goes to the bottom |
| `s` | Shear: column x slides up by x |
| `t` | Transpose: mirror across the diagonal |
| `p` | Projective swap: the left column and the arc trade places |
| `0` | Reset to the start |
| `q` | Quit |

The same keys are listed along the bottom of the window.

To save a still image instead, without opening a window:

```bash
manim -s -qm app.py PlaneExplorer
```

The image goes to `media/images/app/`.

## Tests

Run from the project root:

```bash
python3 -m pytest
```

The generation tests for n = 5 take a few seconds. Skip them with:

```bash
python3 -m pytest -m "not slow"
```
