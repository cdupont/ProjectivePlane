"""How things look: icons, colours and positions.

Used by the renderer; no Manim here, so it can be tested without a window.
Positions are in units of the grid spacing, centred on the grid: the
renderer scales them to fit the frame.
"""

import math
from dataclasses import dataclass

from layout import ArcSlot, GridLayout, GridSlot, Slot
from plane import Point

# one per point, so at least n² + n + 1 = 57 for n = 7. All are in DejaVu
# Sans, Pango's default sans-serif font here. The most pictorial come first,
# since n = 5 uses only the first 31.
ICONS = (
    "★♥♦♣♠☀☂☁✈☺☎✉☯♫❄⌘☘⚓⚑⚙⚛⚡☕✂✎✿♞♛☾☢♻"
    "⚖⚔☠☸♪☄❖⚜♨✌☝✍☃☔⚒⚗☤☥♆⚕✇✒✓✗✠✡"
)

# one per key point (n + 1 = 8 for n = 7), distinct on a black background
COLOURS = (
    "#E6194B",  # red
    "#3CB44B",  # green
    "#4363D8",  # blue
    "#F58231",  # orange
    "#911EB4",  # purple
    "#42D4F4",  # cyan
    "#F032E6",  # magenta
    "#FFE119",  # yellow
)

# how far the arc sits outside the grid's corners, in grid spacings
ARC_MARGIN = 1.5


def icon(point: Point) -> str:
    """The point's icon, fixed for the whole session."""
    return ICONS[point]


def colours(key_points: tuple[Point, ...]) -> dict[Point, str]:
    """Each key point's colour, used for its lines; it follows the point."""
    return dict(zip(key_points, COLOURS, strict=False))


def arc_radius(order: int) -> float:
    """Radius of the arc: the grid's half-diagonal plus a margin."""
    return (order - 1) / 2 * math.sqrt(2) + ARC_MARGIN


def drawn_slope(slope: int, order: int) -> int:
    """The slope a line is drawn with: m, or m - n when m > n / 2.

    Both give the same points mod n; the smaller one wraps around the grid
    less, so slope n - 1 is drawn as a falling diagonal.
    """
    return slope if slope <= order // 2 else slope - order


def arc_angle(slope: int | None, order: int) -> float:
    """The angle of an arc slot, in radians: where its lines point.

    Slope m is at atan of its drawn slope, so the falling slopes sit below
    horizontal and the arc spans nearly a half circle; vertical is at 90°.
    """
    if slope is None:
        return math.pi / 2
    return math.atan(drawn_slope(slope, order))


def arc_span(order: int) -> tuple[float, float]:
    """The arc's start and end angles, in radians: its lowest slot to vertical."""
    return min(arc_angle(m, order) for m in range(order)), math.pi / 2


def position(slot: Slot, order: int) -> tuple[float, float]:
    """The slot's (x, y) position, centred on the grid centre.

    Grid slot (x, y) is x columns right and y rows up from the bottom-left.
    Arc slots sit on a quarter circle around the grid centre, at arc_angle.
    """
    match slot:
        case GridSlot(x, y):
            half = (order - 1) / 2
            return (x - half, y - half)
        case ArcSlot(slope):
            angle = arc_angle(slope, order)
            radius = arc_radius(order)
            return (radius * math.cos(angle), radius * math.sin(angle))


def positions(layout: GridLayout) -> dict[Point, tuple[float, float]]:
    """Each point's (x, y) position, from its slot."""
    return {layout.point_at(slot): position(slot, layout.order) for slot in layout.slots()}


# Drawing lines. A line of the grid runs through its n grid points in order
# along its direction, and is joined to its point on the arc. Positions are
# in grid spacings; the grid's edges are half a spacing outside its points.

Polyline = list[tuple[float, float]]

# the length of an arrowhead where a line wraps, in grid spacings
ARROW_TIP = 0.25


@dataclass(frozen=True)
class Piece:
    """Part of a drawn line. Where the line wraps around the grid, the step
    up to the edge ends with an arrowhead."""

    points: Polyline
    arrow: bool = False  # an arrowhead at the last point


def is_arc_line(layout: GridLayout, line) -> bool:
    """True for the line made only of arc points: it is drawn as the arc."""
    return all(isinstance(layout.slot_of(p), ArcSlot) for p in line)


def line_path(layout: GridLayout, line) -> list[Piece]:
    """The pieces a line is drawn with, in grid spacings.

    The grid part runs through the line's points one step at a time. A step
    that leaves the grid through the top (or bottom) edge continues from the
    opposite edge, as on a torus: the piece up to the edge it leaves by
    ends with an arrowhead, and the next piece starts from the edge it
    comes back in by. A
    last piece curves from the line's grid point nearest the arc to its
    point there. The line made only of arc points has no pieces: see
    is_arc_line.
    """
    n = layout.order
    slots = [layout.slot_of(p) for p in line]
    grid = [s for s in slots if isinstance(s, GridSlot)]
    if not grid:
        return []
    (arc,) = [s for s in slots if isinstance(s, ArcSlot)]
    edge = n - 0.5  # the top and right edges; the bottom and left are at -0.5

    pieces: list[Piece] = []
    if arc.slope is None:  # vertical: one column, bottom to top
        x = grid[0].x
        pieces.append(Piece([(x, y) for y in range(n)]))
    else:
        start = next(s for s in grid if s.x == 0)
        d = drawn_slope(arc.slope, n)
        solid = [(0, start.y)]
        y = start.y
        for x in range(n - 1):
            target = y + d
            if 0 <= target <= n - 1:
                solid.append((x + 1, target))
            else:
                # leave through one edge, come back through the other
                exit_y, enter_y = (edge, -0.5) if target > n - 1 else (-0.5, edge)
                t = (exit_y - y) / d
                target %= n
                if len(solid) > 1:
                    pieces.append(Piece(solid))
                pieces.append(Piece([(x, y), (x + t, exit_y)], arrow=True))
                solid = [(x + t, enter_y), (x + 1, target)]
            y = target
        if len(solid) > 1:
            pieces.append(Piece(solid))

    half = (n - 1) / 2
    centred = [
        Piece([(x - half, y - half) for x, y in piece.points], piece.arrow) for piece in pieces
    ]
    direction = (0.0, 1.0) if arc.slope is None else (1.0, float(drawn_slope(arc.slope, n)))
    arc_xy = position(arc, n)
    grid_xy = [position(s, n) for s in grid]
    nearest = min(grid_xy, key=lambda p: math.dist(p, arc_xy))
    return centred + [Piece(join(nearest, direction, arc_xy))]


def arrowhead(start: tuple[float, float], end: tuple[float, float]) -> Polyline:
    """The triangle of an arrowhead at `end`, pointing from start to end.

    Its tip is at `end` and it is ARROW_TIP long, along the line.
    """
    length = math.dist(start, end)
    ux, uy = (end[0] - start[0]) / length, (end[1] - start[1]) / length
    base = (end[0] - ARROW_TIP * ux, end[1] - ARROW_TIP * uy)
    half = ARROW_TIP * 0.45  # half the base's width
    return [end, (base[0] - half * uy, base[1] + half * ux), (base[0] + half * uy, base[1] - half * ux)]


JOIN_SAMPLES = 24  # points along the curve joining a line to the arc


def join(start: tuple[float, float], direction: tuple[float, float],
         end: tuple[float, float]) -> Polyline:
    """A smooth curve from a line's grid point to its arc point.

    It leaves the grid point along the line's direction, so the line does
    not break, then bends once towards the arc point. For a line through
    the grid centre the arc point is straight ahead, and the curve is
    straight. A quadratic Bezier curve, sampled.
    """
    length = math.hypot(*direction)
    ux, uy = direction[0] / length, direction[1] / length
    ahead = (end[0] - start[0]) * ux + (end[1] - start[1]) * uy  # > 0: the arc is ahead
    control = (start[0] + ahead * ux, start[1] + ahead * uy)
    curve = []
    for i in range(JOIN_SAMPLES + 1):
        t = i / JOIN_SAMPLES
        a, b, c = (1 - t) ** 2, 2 * (1 - t) * t, t**2
        curve.append((
            a * start[0] + b * control[0] + c * end[0],
            a * start[1] + b * control[1] + c * end[1],
        ))
    return curve
