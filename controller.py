"""Input handling: what each key and click does.

The Manim scene receives the events and delegates to the pure functions
here, so they stay testable without a window.
"""

import math
from dataclasses import replace

from layout import GridLayout
from plane import Point
from style import position
from view_state import ViewState

# how close a click must be to a point to pick it, in grid spacings
PICK_RADIUS = 0.45


def key_points(layout: GridLayout) -> tuple[Point, ...]:
    """The point each number key controls: key k + 1 -> key_points[k].

    Keys follow the slope: 1 = horizontal, 2 = slope 1, .., n = slope n-1,
    n+1 = vertical. A key belongs to its point, not its slot,
    so it keeps controlling that point wherever transformations move it.
    Computed once, from the starting layout: the points on its arc.
    """
    return layout.arc


def pick(layout: GridLayout, xy: tuple[float, float]) -> Point | None:
    """The point under a click at xy (in grid spacings), or None."""
    slot = min(layout.slots(), key=lambda s: math.dist(position(s, layout.order), xy))
    if math.dist(position(slot, layout.order), xy) > PICK_RADIUS:
        return None
    return layout.point_at(slot)


def click(state: ViewState, point: Point | None) -> ViewState:
    """Select the clicked point; clicking it again, or empty space, clears."""
    if point is None or point == state.selected:
        return replace(state, selected=None)
    return replace(state, selected=point)
