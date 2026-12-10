"""How things look: icons, colours and positions.

Used by the renderer; no Manim here, so it can be tested without a window.
Positions are in units of the grid spacing, centred on the grid: the
renderer scales them to fit the frame.
"""

import math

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
ARC_MARGIN = 1.0


def icon(point: Point) -> str:
    """The point's icon, fixed for the whole session."""
    return ICONS[point]


def colours(key_points: tuple[Point, ...]) -> dict[Point, str]:
    """Each key point's colour, used for its lines; it follows the point."""
    return dict(zip(key_points, COLOURS, strict=False))


def arc_radius(order: int) -> float:
    """Radius of the arc: the grid's half-diagonal plus a margin."""
    return (order - 1) / 2 * math.sqrt(2) + ARC_MARGIN


def arc_angle(slope: int | None, order: int) -> float:
    """The angle of an arc slot, in radians.

    Horizontal is at 0°, slope 1 at 45° and vertical at 90°, where their
    grid lines point. Slopes 2 .. n-1 wrap around the grid, so they have no
    direction of their own: they are spaced evenly between 45° and 90°.
    """
    if slope is None:
        return math.pi / 2
    if slope == 0:
        return 0.0
    return math.pi / 4 * (1 + (slope - 1) / (order - 1))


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
