# Spec: Interactive projective plane explorer

## 1. Intro

### Purpose
A small interactive Manim application to explore a finite projective plane
of order n (n prime, default 5). The plane is shown as an affine grid plus
its points at infinity. The user selects points, shows lines, and applies
transformations to see how the structure behaves.

### Concepts
| Term | Meaning |
|---|---|
| Affine plane | the n×n grid of points (x, y), coordinates mod n; (0, 0) is bottom-left |
| Line | the n points of y = mx + b (or x = c), plus its point at infinity |
| Direction / parallel class | the n parallel lines sharing a slope; n+1 classes in all |
| Point at infinity | one per direction, where its n parallel lines meet |
| Line at infinity | the line made of the n+1 points at infinity |

### User experience
On launch the window shows:
- the n×n grid of points, flat, facing the camera;
- the n+1 points at infinity on an arc around the top-right corner of the grid.

The user can then:
- click a point to show every line through it;
- press 1..n+1 to switch on/off the lines through each point at infinity;
- press r to roll the rows (top row goes to the bottom);
- press s to shear the columns.

## 2. Requirements

### Functional
- F1. Initial view: n² affine points in a grid, (0, 0) at the bottom-left.
  The n+1 points at infinity sit on a quarter circle centred on the grid
  centre, with radius greater than the grid's half-diagonal, at angle
  atan(m) for slope m. This places:
  - the vertical direction (90°) above the grid, centred;
  - the horizontal direction (0°) right of the grid, centred;
  - slope 1 (45°) towards the top-right corner;
  - slopes 2..n−1 between slope 1 and vertical, at the angle of their lines.
  Each point is labelled.
- F2. Point selection: left-click on a point (affine or at infinity) highlights
  it and shows the n+1 lines through it. Clicking it again, or on empty space,
  clears the selection.
- F3. Line display: a line is drawn through its n affine points, wrapping
  around the grid edges mod n, and joined to its point at infinity on the
  arc. The line at infinity is drawn along the arc.
- F4. Line toggles: keys 1..n+1 each toggle the n lines through one point at
  infinity. The key belongs to that point: after a transformation the
  highlighted lines follow it, and the key still controls the same point
  wherever it sits on the arc. Initial order by angle: 1 = horizontal,
  2 = slope 1, 3..n = slopes 2..n−1, n+1 = vertical. Toggles combine with
  the selection.
- F5. Roll (r): (x, y) → (x, y+1) mod n. The top row goes to the bottom and
  every other row moves up one. This is a translation: every line maps to a
  parallel line, so all points at infinity stay fixed. Animation: rows slide
  up, and the top row moves to the bottom. n presses return to the start.
- F6. Shear (s): (x, y) → (x, y+x) mod n, fixing the bottom-left point and
  the left column. Each press shears by one more step. Animation: column x
  slides up by x, and points past the top wrap to the bottom. The line
  y = mx + b becomes y = (m+1)x + b, so the vertical point at infinity stays
  fixed and the others move one slot along the arc (slope m → m+1,
  slope n−1 → horizontal). n presses return to the start.
- F7. Reset: a key (0) returns to the initial view.
- F8. All transitions are animated (≈0.5–1 s), never instant jumps.

### Mathematical
- M1. The plane satisfies the axioms: n²+n+1 points and lines, n+1 points
  per line, two lines meet in exactly one point.
- M2. Every displayed line is computed from the model, never drawn by hand.
- M3. Transformations are collineations: they send lines to lines. After
  each one, the display matches the transformed model.

### Visual
- V1. Each point at infinity has its own colour, used for its lines. The
  colour follows the point when it moves along the arc.
- V2. Labels always face the camera.
- V3. A small on-screen help line lists the keys.

### Technical
- T1. Manim Community Edition with the OpenGL renderer (needed for live
  keyboard and mouse input).
- T2. Launch: `manim --renderer=opengl -p app.py PlaneExplorer`.
- T3. The order n is a parameter (default 5); any prime ≤ 7 must stay readable.

## 3. Architecture

| Component | Responsibility |
|---|---|
| Model | Projective plane: points, lines, directions, the affine grid, transformations as point permutations. Pure Python, no Manim. |
| View state | What is shown: selected point, toggled points at infinity, current positions. Plain data. |
| Renderer | Builds mobjects from model + view state: points, labels, arc, lines. Animates between two states. |
| Controller | The scene: receives key and mouse events, updates view state, asks the renderer to animate. |

Event flow:

```
input event → Controller → new ViewState (+ model transform)
            → Renderer animates old → new
```

- Points are identified by a fixed id. Transformations move ids to new
  positions, so selections and toggles (F4) follow them.
- Hit-testing: a mouse click gives scene coordinates. The controller picks
  the nearest point within a radius, or nothing.
- Line geometry: on the flat grid a line wraps around the edges. It is drawn
  as segments between consecutive points on the grid, plus one segment to
  its point at infinity on the arc.

## 4. Implementation

### Manim specifics
- The scene subclass overrides `on_key_press(symbol, modifiers)` and
  `on_mouse_press(point, button, modifiers)`. Its `construct()` ends with
  `self.interactive_embed()` to keep the window live.
- Risk: by default Manim CE binds `r` (camera reset) and `q` (quit) in
  `on_key_press`. Our override must handle `r` before falling back to the
  default, and keep `q` for quit.
- Animations triggered from events run through `self.play(...)` inside the
  handler.

### Milestones
1. Model: plane construction, affine grid, directions, roll and shear as
   permutations; tests.
2. Static view: grid, arc of points at infinity, labels, colours (F1).
3. Mouse selection and lines through a point (F2, F3).
4. Line toggles (F4).
5. Roll (F5), then shear (F6), then reset (F7).
6. Help overlay and polish (V3, F8).

### Testing
- Model: pytest on the axioms, lines as wrapped straight lines, roll and
  shear as collineations (with their effect on the points at infinity),
  and n presses being the identity, for n = 2, 3, 5, 7.
- App: manual checklist per milestone (click each kind of point, each key).
