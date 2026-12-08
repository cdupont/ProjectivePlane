"""Wrap the affine grid of the order-5 projective plane around a cone.

The columns of the grid all end at the same point at infinity
(at_infinity[0]). Wrapping the grid around a cone makes that literal: the
columns become the cone's straight lines (rulings) and meet at its tip, which
is that point at infinity. Rows become circles around the cone, which matches
their wrap-around mod `order`.

The animation runs in three steps, each driven by one ValueTracker:
  1. converge: the columns tilt towards an apex coming in from infinity,
     turning the grid into a flat circular sector;
  2. roll: the sector rolls up into a cone without stretching (distances
     along the surface are kept), as paper would;
  3. spin: the cone turns about its axis. A turn of 1/order is the column
     shift c -> c + 1, a translation, so the plane (the set of cards) is
     unchanged.

Render:  manim -pql cone_scene.py ConeScene
"""

import math

from manim import *

from projective_plane import PLANE_OF_ORDER_5

GRID = PLANE_OF_ORDER_5.affine_grid()
N = len(GRID.grid)

SPACING = 1.0  # distance between neighbouring cells, kept on the cone surface
SIN_ALPHA = 0.5  # sine of the cone's half-angle at the tip: 0.5 gives 60 degrees
# distance from the tip to row 0, chosen so that one row (N cells) closes
# exactly into a full circle on the cone
R_TIP = N * SPACING / (TAU * SIN_ALPHA)
# distance from the tip to the last row
R_MAX = R_TIP + (N - 1) * SPACING
CONE_HEIGHT = R_MAX * math.sqrt(1 - SIN_ALPHA**2)

COLUMN_COLOR = YELLOW
ROW_COLOR = BLUE
POINT_COLOR = WHITE
TIP_COLOR = RED
# diagonal families to draw, as slope -> colour. A slope-m line steps one row
# down and m columns across (AffineGrid.step); -1 is the same family as N - 1.
# Add 2 and -2 (= 3) to draw every family of the plane.
DIAGONALS = {1: GREEN, -1: ORANGE}


def column_x(c: float) -> float:
    """Horizontal position of column c in the flat grid, centred on the grid."""
    return (c - (N - 1) / 2) * SPACING


def surface_point(d: float, x: float, converge: float, roll: float, spin: float) -> np.ndarray:
    """Where a point of the flat grid sits at a given stage of the animation.

    The point is given in flat grid coordinates: `x` across the grid and `d`
    down from row 0 (row r is at d = r * SPACING). d can go negative, up to
    -R_TIP, to draw the columns up to the tip.

    converge (0 -> 1): the apex comes in from infinity to distance R_TIP
    above row 0. Distances along row 0 and down each column are kept, so the
    grid bends into a sector instead of stretching.

    roll (0 -> 1): the sector rolls into a cone about the axis through the
    apex. The sine of the half-angle goes from 1 (flat) to SIN_ALPHA; scaling
    the angle around the axis by 1 / sine keeps every distance on the
    surface, so the cone is the same sheet, bent.

    spin: extra rotation about the cone's axis, in radians.
    """
    # curvature of row 0: 0 is a straight row (apex at infinity)
    k = max(converge, 1e-6) / R_TIP
    rho = 1 / k + d  # distance from the apex
    theta = k * x  # angle from the apex, keeping arc length along row 0

    sin_a = 1 - roll * (1 - SIN_ALPHA)
    cos_a = math.sqrt(max(0.0, 1 - sin_a**2))
    psi = theta / sin_a + spin  # angle around the cone's axis

    # apex at (0, 1/k); written as differences so nothing blows up as k -> 0
    point = np.array([
        rho * sin_a * math.sin(psi),
        (1 - sin_a * math.cos(psi)) / k - d * sin_a * math.cos(psi),
        -rho * cos_a,
    ])

    # keep the picture centred: on the flat grid at first, then on the sector
    # (apex at the top), then on the middle of the cone's axis
    grid_centre = np.array([0, -(N - 1) / 2 * SPACING, 0])
    shape_centre = np.array([0, R_TIP - (1 - roll) * R_MAX / 2, -roll * CONE_HEIGHT / 2])
    return point - ((1 - converge) * grid_centre + converge * shape_centre)


def cell_point(r: float, c: float, converge: float, roll: float, spin: float) -> np.ndarray:
    return surface_point(r * SPACING, column_x(c), converge, roll, spin)


class ConeScene(ThreeDScene):
    def construct(self):
        converge = ValueTracker(0)
        roll = ValueTracker(0)
        spin = ValueTracker(0)

        def state():
            return converge.get_value(), roll.get_value(), spin.get_value()

        def curve(points: list[np.ndarray], color, width) -> VMobject:
            return VMobject(stroke_color=color, stroke_width=width).set_points_smoothly(points)

        # columns: from just above row 0 on the flat grid, growing up to the
        # apex as it comes in from infinity
        def columns() -> VGroup:
            a, b, s = state()
            top = -(0.6 * SPACING + a * (R_TIP - 0.6 * SPACING))
            bottom = (N - 1) * SPACING
            return VGroup(*(
                curve(
                    [surface_point(d, column_x(c), a, b, s) for d in np.linspace(top, bottom, 12)],
                    COLUMN_COLOR, 3,
                )
                for c in range(N)
            ))

        # rows: drawn from column 0 to column N - 1, plus a closing segment to
        # a ghost column N, which lands back on column 0 once the row closes
        # into a circle on the cone. The closing segment fades in as the cone
        # rolls up, so it doesn't stick out of the flat grid or sector.
        def rows() -> VGroup:
            a, b, s = state()
            group = VGroup()
            for r in range(N):
                main = [cell_point(r, c, a, b, s) for c in np.linspace(0, N - 1, 6 * (N - 1) + 1)]
                closing = [cell_point(r, c, a, b, s) for c in np.linspace(N - 1, N, 7)]
                group.add(curve(main, ROW_COLOR, 2))
                group.add(curve(closing, ROW_COLOR, 2).set_stroke(opacity=b))
            return group

        # diagonals: the lines of each slope family, taken from the grid so they
        # are exactly the plane's lines, drawn one step (row to row) at a time.
        # On the cone each becomes a spiral. A step that wraps past the grid's
        # edge is drawn to a ghost column (-1 or N), like the rows' closing
        # segments, and fades in as the cone rolls up.
        def diagonals() -> VGroup:
            a, b, s = state()
            group = VGroup()
            for slope, color in DIAGONALS.items():
                direction = GRID.at_infinity[slope % N + 1]
                for cells in GRID.lines_towards(direction):
                    for r, c in cells[:-1]:
                        end = c + slope
                        wraps = not 0 <= end < N
                        samples = [
                            cell_point(r + t, c + slope * t, a, b, s)
                            for t in np.linspace(0, 1, 7)
                        ]
                        group.add(curve(samples, color, 2).set_stroke(opacity=b if wraps else 1))
            return group

        column_lines = always_redraw(columns)
        row_lines = always_redraw(rows)
        diagonal_lines = always_redraw(diagonals)

        # points with their numbers; they keep facing the camera
        points = VGroup()
        for r in range(N):
            for c in range(N):
                dot = Dot(radius=0.08, color=POINT_COLOR)
                label = Text(str(GRID.grid[r][c]), font_size=20)
                # call_updater places them now, not only once an animation runs
                dot.add_updater(
                    lambda m, r=r, c=c: m.move_to(cell_point(r, c, *state())),
                    call_updater=True,
                )
                label.add_updater(
                    lambda m, r=r, c=c: m.move_to(cell_point(r, c, *state()) + 0.22 * (UP + RIGHT)),
                    call_updater=True,
                )
                points.add(dot, label)

        # the point at infinity of the columns, shown at the apex once it arrives
        tip_dot = Dot(radius=0.12, color=TIP_COLOR)
        tip_label = Text(str(GRID.at_infinity[0]), font_size=24, color=TIP_COLOR)
        tip_dot.add_updater(
            lambda m: m.move_to(surface_point(-R_TIP, 0, *state())), call_updater=True
        )
        tip_label.add_updater(
            lambda m: m.move_to(surface_point(-R_TIP, 0, *state()) + 0.3 * (UP + RIGHT)),
            call_updater=True,
        )

        self.add_fixed_orientation_mobjects(*points)
        self.add(row_lines, diagonal_lines, column_lines, points)
        self.wait()

        # 1. the apex comes in from infinity: parallel columns now meet
        self.play(converge.animate.set_value(1), run_time=4)
        # registering also adds them to the scene, so only now, after the apex arrived
        self.add_fixed_orientation_mobjects(tip_dot, tip_label)
        # they weren't in the scene while the apex moved: catch up before Flash reads the position
        tip_dot.update()
        tip_label.update()
        self.play(FadeIn(tip_dot, tip_label), Flash(tip_dot, color=TIP_COLOR))
        self.wait()

        # 2. roll the sector into a cone, turning the camera to see it side-on
        self.move_camera(phi=70 * DEGREES, theta=-90 * DEGREES, added_anims=[roll.animate.set_value(1)], run_time=4)
        self.wait()

        # 3. spin one step at a time (c -> c + 1), then a full slow turn
        for _ in range(2):
            self.play(spin.animate.increment_value(TAU / N), run_time=1.5)
            self.wait(0.5)
        self.play(spin.animate.increment_value(TAU), run_time=8, rate_func=linear)
        self.wait()
