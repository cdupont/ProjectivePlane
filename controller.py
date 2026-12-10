"""Input handling: what each key and click does.

For now only which point each number key controls. The Manim scene that receives the events
(milestone 4) delegates to the pure functions here, so they stay testable
without a window.
"""

from layout import GridLayout
from plane import Point


def key_points(layout: GridLayout) -> tuple[Point, ...]:
    """The point each number key controls: key k + 1 -> key_points[k].

    Keys follow the arc by angle: 1 = horizontal, 2 = slope 1, ..,
    n = slope n-1, n+1 = vertical. A key belongs to its point, not its slot,
    so it keeps controlling that point wherever transformations move it.
    Computed once, from the starting layout: the points on its arc.
    """
    return layout.arc
