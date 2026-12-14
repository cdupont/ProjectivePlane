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
- the n+1 points at infinity on an arc around the top-right corner of the grid;
- a help line listing the keys, along the bottom.

The user can then:
- click a point to show every line through it, or Shift-click to add it
  to the selection;
- press 1..n+1 to select a point at infinity, as clicking it does;
- press r to roll the rows (top row goes to the bottom);
- press s to shear the columns;
- press t to transpose the grid (mirror across the diagonal);
- press p to swap the left column with the line at infinity;
- press 0 to go back to the start.

For n = 2, 3 and 5, r, s, t and p together reach every collineation of
the plane, so every possible arrangement of the grid and arc. For n = 7
they reach a third of them (see M4).

## 2. Requirements

### Functional
| ID | Name | Description |
|---|---|---|
| F1 | Initial view | n² affine points in a grid, (0, 0) at the bottom-left. Every point, affine or at infinity, is shown as its icon (V2). The n+1 points at infinity sit on an arc centred on the grid centre (radius > half-diagonal), each where its lines point as drawn (F3): slope m is drawn with m, or m − n when m > n/2 (for n = 5: 0, 1, 2, −2, −1), and sits at angle atan of that slope; vertical is at 90°, above the grid. So horizontal is at 0°, right of the grid; slope 1 at 45°, towards the top-right corner; the falling slopes below horizontal, towards the bottom right. The arc spans from the lowest of them to vertical: nearly a half circle. |
| F2 | Point selection (left-click) | Highlights the clicked point (affine or at infinity) and shows the n+1 lines through it. Clicking it again, or on empty space, clears the selection. Holding Shift adds the point to the selection instead, or takes it out if it is already selected: each selected point is circled, and the lines through all of them are shown, a shared line once. |
| F3 | Line display | A line is drawn through its n affine points, wrapping around the grid edges mod n; where it wraps, the line stops short of the edge it leaves by and ends with an arrowhead pointing out, and comes back in as far inside the opposite edge, led in by a few dots on the line. Both leave a third of an arrowhead's length clear of the edge. It is joined to its point at infinity on the arc by a smooth curve: it leaves the line's grid point nearest the arc along the line's direction, so the line does not break, then bends once towards the arc point (straight, for a line through the grid centre). A line of slope m > n/2 is drawn with slope m − n (the same points mod n, less wrapping): slope n − 1 is a falling diagonal. The line at infinity is drawn along the arc. |
| F4 | Point keys (1..n+1) | Each key selects one point at infinity, exactly as clicking it does (F2): its icon is circled and its n+1 lines are shown; pressing the key again clears the selection, and Shift adds to it, as with the mouse. The key belongs to that point: after a transformation the key still selects it wherever it sits, on the arc or (after F8) on the grid. The n+1 key points always form one line, the image of the original line at infinity. Keys follow the arc as shown at the start, from the top icon to the bottom one: 1 = vertical, then the drawn slopes from the steepest rising to the steepest falling (for n = 5: vertical, 2, 1, 0, −1, −2). |
| F5 | Roll (r) | (x, y) → (x, y+1) mod n: the top row goes to the bottom, the other rows move up one. A translation, so all points at infinity stay fixed. n presses return to the start. |
| F6 | Shear (s) | (x, y) → (x, y+x) mod n, fixing the bottom-left point and the left column; column x slides up by x, wrapping past the top. y = mx + b becomes y = (m+1)x + b: the vertical point at infinity stays fixed, the others move one slot along the arc (slope m → m+1, slope n−1 → horizontal). n presses return to the start. |
| F7 | Transpose (t) | (x, y) → (y, x): a mirror across the diagonal through the bottom-left point. y = mx + b becomes x = my + b, so slope m → 1/m: horizontal and vertical swap, slope 1 stays fixed, the other slopes swap in pairs along the arc. 2 presses return to the start. |
| F8 | Projective swap (p) | In homogeneous coordinates (x : y : z) → (z : y : x), with affine (x, y) = (x : y : 1). Swaps the left column with the line at infinity: (0, y) ↔ the point at infinity of slope y ((0, 0) ↔ horizontal), and the vertical point at infinity, on both lines, stays fixed. The other grid points move within the grid: (x, y) → (1/x, y/x), so columns 1..n−1 are permuted and reordered. Points cross between grid and arc. 2 presses return to the start. |
| F9 | Reset (0) | Returns to the initial view. |
| F10 | Animation | Moves and reset are animated (≈0.5–1 s), never instant jumps. Selection changes are immediate. |

### Mathematical
| ID | Name | Description |
|---|---|---|
| M1 | Axioms | n²+n+1 points and lines, n+1 points per line, two lines meet in exactly one point. |
| M2 | Computed lines | Every displayed line is computed from the model, never drawn by hand. |
| M3 | Collineations | Transformations send lines to lines; after each one, the display matches the model under the current layout (the model itself never changes). |
| M4 | Generation | For n = 2, 3 and 5, r, s, t and p together generate the full collineation group PGL(3, n), of order n³(n³−1)(n²−1) (372,000 for n = 5): every arrangement of the points in the grid and arc slots that keeps lines as lines is reachable. s, t, p alone already suffice; r is kept because it is the most readable move. For n = 7 they generate only PSL(3, 7), a third of PGL(3, 7) (1,876,896 of 5,630,688): as matrices, r and s have determinant 1 and t and p −1, and −1 is a cube mod 7, so every move they make has a cube as its determinant, which scaling a matrix (by λ, its determinant by λ³) cannot change. Mod 7 only 1 and 6 are cubes, so a collineation such as x → 3x (determinant 3) is out of reach. For n = 2, 3, 5 every number is a cube mod n, and the two groups are the same. |

### Visual
| ID | Name | Description |
|---|---|---|
| V1 | Direction colours | Each key point (F4) has its own colour, which follows it wherever it goes, including onto the grid (F8). Every line except the key points' own line meets that line in exactly one key point, and takes its colour; the key points' line is grey. |
| V2 | Icons | Each point has its own icon (a pictogram), fixed for the whole session: the icon identifies the point and follows it through every transformation, so the user sees where each point goes. n²+n+1 distinct icons are needed (31 for n = 5, 57 for n = 7). Icons always face the camera. |
| V3 | Help | A small help line along the bottom of the window lists the keys; the picture is fitted above it. |

### Technical
| ID | Name | Description |
|---|---|---|
| T1 | Renderer | Manim Community Edition with the OpenGL renderer (needed for live keyboard and mouse input). |
| T2 | Launch | `manim --renderer=opengl -p app.py PlaneExplorer` |
| T3 | Order | n is a parameter (default 5); any prime ≤ 7 must stay readable. |

## 3. Architecture

| Component | Responsibility |
|---|---|
| Model | The projective plane as an incidence structure: points (ids, one icon each) and lines (sets of points). No coordinates, nothing about the screen. Used to check that transformations send lines to lines. Pure Python, no Manim. |
| GridLayout | How the plane is shown: which point is where. Fields: the order, `grid[x][y]` (the point at column x, row y) and `arc[m]` (the point at slope m; `arc[n]` vertical). Each slot has homogeneous coordinates (x : y : z), from which the starting layout builds the model's lines. Rejects any layout where a point is missing or repeated. Lookups both ways (point at a slot, slot of a point). The transformations r, s, t, p take no arguments and return a new layout, leaving the old one for the animation. Pure Python, no Manim. |
| View state | What is shown: the current GridLayout and the selected point. Plain data, replaced (never changed) on each event. |
| View | Builds mobjects from model + view state: points (icons), arc, lines. Animates between two states. Its look comes from a style module (no Manim): one icon per point, one colour per key point, and each slot's position. |
| Controller | The scene: receives key and mouse events, updates view state, asks the view to animate. Owns the F4 key order: key k+1 → the point it controls. |

```mermaid
flowchart LR
    user([User]) -- "key / mouse" --> ctrl

    subgraph scene["Manim scene (OpenGL window)"]
        ctrl["Controller<br/>on_key_press · on_mouse_press<br/>hit-testing · key → point"]
        rend["View<br/>icons · arc · lines<br/>animates old → new"]
    end

    model["Model (pure Python)<br/>points · lines"]
    layout["GridLayout (pure Python)<br/>grid · arc · coordinates<br/>r · s · t · p → new layout"]
    vs["ViewState (plain data)<br/>layout · selection"]

    layout -- "builds" --> model
    ctrl -- "transform" --> layout
    ctrl -- "new ViewState" --> vs
    vs -- "old + new" --> rend
    rend -- "lines through points" --> model
    rend -- "slots" --> layout
    rend -- "self.play(...)" --> screen([Screen])
```

- Points are identified by a fixed id. Transformations move ids to new
  positions, so the selection and the keys (F4) follow them.
- A transformation acts on positions, not ids: the point in slot X
  (grid (x, y) or arc slope m) moves to slot f(X). It returns a new
  GridLayout; if f is not a bijection, the new layout is rejected. Every
  slot is always occupied, so after p the arc still shows a full line,
  just made of other ids.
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
- By default Manim moves the camera from the mouse, which would tilt or
  shift the flat view and break hit-testing in scene coordinates: a
  left-button drag rotates it (`on_mouse_drag`), moving the mouse with
  Shift held pans it (`on_mouse_motion`), and the wheel zooms it
  (`on_mouse_scroll`). The scene overrides all three: the drag and the
  wheel do nothing, and the motion only follows the mouse.
  `interactive_embed()` needs IPython.
- Animations triggered from events are not played inside the handler:
  events arrive while the window is handing them out, and an animation
  played there makes the window hold back the next event, so a key seems
  to need pressing twice. The handler puts the animation on the scene's
  queue instead (`self.queue`, a `MethodWithArgs`), and the interactive
  loop plays it.

### Milestones
1. Data structures: the model (points as ids, lines as sets of points),
   the GridLayout (order, grid, arc; slot coordinates; it builds the
   model's lines and rejects a missing or repeated point), the view state
   (layout, selection), the controller's key → point map (F4),
   and the style (icons, colours, slot positions). Signatures of the four
   transformations, with no bodies yet. Tests of the axioms (M1), the
   layout, the key order and the style.
2. Layout transformations: the slot helpers behind roll, shear, transpose
   and projective swap; tests that each sends lines to lines (M3).
3. Static view: grid, arc of points at infinity, icons, colours (F1, V2).
4. Mouse selection and lines through a point (F2, F3).
5. Point keys (F4).
6. Roll (F5), then shear (F6), then transpose (F7), then reset (F9).
7. Projective swap (F8): points moving between grid and arc, keys and
   colours following them.
8. Help overlay and polish (V3, F10).

### Testing
- Model and layout: pytest on the axioms, lines as wrapped straight lines, roll,
  shear, transpose and projective swap as collineations (with their effect
  on the points at infinity), n presses of r and s and 2 presses of t and
  p being the identity, for n = 2, 3, 5, 7.
- Generation (M4): the group generated by r, s, t, p has order
  n³(n³−1)(n²−1), for n = 2, 3, 5. For n = 7 it should have a third of
  that, n³(n³−1)(n²−1)/3; checking it, at 1.9 million elements, needs
  Schreier–Sims rather than brute-force closure.
- App: manual checklist per milestone (click each kind of point, each key).
