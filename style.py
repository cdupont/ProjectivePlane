"""How things look: icons, colours and positions.

Used by the view (view.py); no Manim here, so it can be tested without a window.
Positions are in units of the grid spacing, centred on the grid: the
view scales them to fit the frame.
"""

import math
from collections.abc import Callable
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


Path = Callable[[float], tuple[float, float]]


def travel(start: Slot, end: Slot, order: int, along_arc: bool = True) -> Path:
    """The path a point takes from one slot to another, as a function of
    the time t from 0 to 1, in grid spacings.

    Between two arc slots it follows the arc, or goes straight if not
    along_arc. Between the grid and the
    arc it goes round the outside of the grid: out from the grid point,
    round by the arc's circle, and in. Within the grid it goes straight.
    Either way it stays within the arc's circle, which the picture fits.
    """
    a, b = position(start, order), position(end, order)
    if along_arc and isinstance(start, ArcSlot) and isinstance(end, ArcSlot):
        radius = arc_radius(order)
        a1, a2 = arc_angle(start.slope, order), arc_angle(end.slope, order)
        return lambda t: _polar(radius, a1 + (a2 - a1) * t)
    if isinstance(start, ArcSlot) != isinstance(end, ArcSlot):
        return _around(a, b, order)
    return lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def _around(a: tuple[float, float], b: tuple[float, float], order: int) -> Path:
    """From a to b round the grid centre: the shorter way, unless that
    would cross the grid (for n = 2, round the bottom runs along the
    bottom row), then the longer way."""
    short = (math.atan2(b[1], b[0]) - math.atan2(a[1], a[0]) + math.pi) % (2 * math.pi) - math.pi
    long = short - math.copysign(2 * math.pi, short)
    paths = [_turning(a, b, turn, order) for turn in (short, long)]
    half = (order - 1) / 2  # the grid's outer points
    clear = lambda path: all(max(map(abs, path(k / 20))) > half for k in range(2, 19))
    return next((path for path in paths if clear(path)), paths[0])


def _turning(a: tuple[float, float], b: tuple[float, float], turn: float, order: int) -> Path:
    """From a to b, turning by `turn` round the grid centre. It moves out
    to the arc's circle by halfway and back in by the end, never beyond
    the circle and never below the picture's lowest point, so it stays in
    the picture. The turning starts and ends gently, so the path leaves a
    and reaches b nearly head-on from the centre, and does not cross the
    grid points beside them."""
    radius = arc_radius(order)
    # the picture's lowest point: the arc's lowest slot, or the grid's bottom row
    floor = min(radius * math.sin(arc_span(order)[0]), -(order - 1) / 2)
    r1, r2 = math.hypot(*a), math.hypot(*b)
    a1 = math.atan2(a[1], a[0])

    def at(t: float) -> tuple[float, float]:
        if t <= 0:
            return a
        if t >= 1:
            return b
        angle = a1 + turn * t * t * (3 - 2 * t)
        # out to the circle by halfway, and back in, but no lower than the floor
        inner = r1 if t < 0.5 else r2
        r = inner + (radius - inner) * math.sin(math.pi * t)
        if r * math.sin(angle) < floor:
            r = floor / math.sin(angle)
        return _polar(r, angle)

    return at


def _polar(radius: float, angle: float) -> tuple[float, float]:
    return (radius * math.cos(angle), radius * math.sin(angle))


def position(slot: Slot, order: int) -> tuple[float, float]:
    """The slot's (x, y) position, centred on the grid centre.

    Grid slot (x, y) is x columns right and y rows up from the bottom-left.
    Arc slots sit on an arc around the grid centre, at arc_angle.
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
# the dots leading a wrapped line back in: how many, over an arrowhead's length
LEAD_IN_DOTS = 3
# how far from the edge a wrapping line stops, and starts again on the other
# side, in grid spacings: room for its arrowhead, or its dots, and a dot's
# spacing more
EDGE_CLEARANCE = ARROW_TIP * (1 + 1 / LEAD_IN_DOTS)


@dataclass(frozen=True)
class Piece:
    """Part of a drawn line. Where the line wraps around the grid, the
    piece going out stops short of the edge and ends with an arrowhead,
    and the piece coming back in starts with a few dots."""

    points: Polyline
    arrow: bool = False  # an arrowhead after the last point
    dots: bool = False  # dots leading in to the first point


def line_path(layout: GridLayout, line) -> list[Piece]:
    """The pieces a line is drawn with, in grid spacings.

    The line runs through its grid points in order, one column (or, if
    vertical, one row) at a time. A step that leaves the grid through the
    top or bottom edge comes back in through the opposite edge, as on a
    torus: the piece so far stops short of the edge and ends with an
    arrowhead, and a new piece starts as far inside the opposite edge
    (EDGE_CLEARANCE), led in by a few dots. A last piece curves from the grid point
    nearest the arc to the line's point there. The line made only of arc
    points has no pieces: it is drawn as the arc itself.
    """
    n = layout.order
    slots = [layout.slot_of(p) for p in line]
    # one point per column, so sorting by (x, y) gives the walk order; a
    # vertical line has one column, sorted bottom to top
    grid = sorted((s for s in slots if isinstance(s, GridSlot)), key=lambda s: (s.x, s.y))
    if not grid:
        return []
    (arc,) = (s for s in slots if isinstance(s, ArcSlot))
    points = [position(s, n) for s in grid]
    dx, dy = (0, 1) if arc.slope is None else (1, drawn_slope(arc.slope, n))

    norm = math.hypot(dx, dy)
    pieces, run, entering = [], [points[0]], False
    for (ax, ay), b in zip(points, points[1:]):
        if b != (ax + dx, ay + dy):  # the step wraps
            edge = math.copysign(n / 2, dy)  # the top or bottom edge it leaves by
            cross = ax + (edge - ay) / dy * dx
            ux, uy = EDGE_CLEARANCE * dx / norm, EDGE_CLEARANCE * dy / norm
            # stop short of the edge, leaving room for the arrowhead...
            pieces.append(Piece(run + [(cross - ux, edge - uy)], arrow=True, dots=entering))
            # ...and start again as far inside the opposite one, leaving room for the dots
            run = [(cross + ux, -edge + uy)]
            entering = True
        run.append(b)
    pieces.append(Piece(run, dots=entering))

    arc_xy = position(arc, n)
    nearest = min(points, key=lambda p: math.dist(p, arc_xy))
    return pieces + [Piece(join(nearest, (dx, dy), arc_xy))]


def arrowhead(start: tuple[float, float], end: tuple[float, float]) -> Polyline:
    """The triangle of an arrowhead at the end of a line from start to end.

    The middle of its base is at `end`, where the line stops; it points on
    along the line, ARROW_TIP long. Returns the tip, then the base corners.
    """
    length = math.dist(start, end)
    ux, uy = (end[0] - start[0]) / length, (end[1] - start[1]) / length
    tip = (end[0] + ARROW_TIP * ux, end[1] + ARROW_TIP * uy)
    half = ARROW_TIP * 0.45  # half the base's width
    return [tip, (end[0] - half * uy, end[1] + half * ux), (end[0] + half * uy, end[1] - half * ux)]


def lead_in(start: tuple[float, float], towards: tuple[float, float]) -> Polyline:
    """The dots leading a line in to `start`, coming from beyond it.

    They lie on the line, on the far side of start from `towards`, evenly
    spaced, the farthest one arrowhead's length away.
    """
    length = math.dist(start, towards)
    ux, uy = (towards[0] - start[0]) / length, (towards[1] - start[1]) / length
    step = ARROW_TIP / LEAD_IN_DOTS
    return [(start[0] - k * step * ux, start[1] - k * step * uy) for k in range(1, LEAD_IN_DOTS + 1)]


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
