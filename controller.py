"""Input handling: what each key and click does.

The Manim scene receives the events and delegates to the pure functions
here, so they stay testable without a window.
"""

import math
from collections.abc import Callable
from dataclasses import replace

from layout import ArcSlot, GridLayout
from plane import Point
from style import position
from view_state import ViewState

# how close a click must be to a point to pick it, in grid spacings
PICK_RADIUS = 0.45

# the key for each transformation of the layout
MOVES: dict[str, Callable[[GridLayout], GridLayout]] = {
    "r": GridLayout.roll,
    "s": GridLayout.shear,
    "t": GridLayout.transpose,
    "p": GridLayout.projective_swap,
}
# moves whose points at infinity go straight to their new places, rather
# than along the arc
STRAIGHT = {GridLayout.transpose}
# the key that returns to the initial view
RESET = "0"


def help_line(order: int) -> str:
    """The keys, in one line, for the bottom of the window."""
    moves = " · ".join(f"{char} {move.__name__.replace('_', ' ')}" for char, move in MOVES.items())
    return f"click or 1–{order + 1} select · Shift adds · {moves} · {RESET} reset · q quit"


def key_points(layout: GridLayout) -> tuple[Point, ...]:
    """The point each number key selects: key k + 1 -> key_points[k].

    The points on the starting layout's arc, from the top of the screen to
    the bottom: 1 = vertical, then the slopes as drawn, steepest rising
    first. A key belongs to its point, not its slot, so it keeps selecting
    that point wherever transformations move it. Computed once, from the
    starting layout.
    """
    n = layout.order
    slots = [ArcSlot(m) for m in range(n)] + [ArcSlot(None)]
    top_down = sorted(slots, key=lambda slot: -position(slot, n)[1])
    return tuple(layout.point_at(slot) for slot in top_down)


def pick(layout: GridLayout, xy: tuple[float, float]) -> Point | None:
    """The point under a click at xy (in grid spacings), or None."""
    slot = min(layout.slots(), key=lambda s: math.dist(position(s, layout.order), xy))
    if math.dist(position(slot, layout.order), xy) > PICK_RADIUS:
        return None
    return layout.point_at(slot)


def click(state: ViewState, point: Point | None, add: bool = False) -> ViewState:
    """Select the clicked point (or the one a key chooses).

    On its own, a click selects just that point; clicking the only
    selected point again, or empty space, clears. With add (Shift held),
    it adds the point to the selection, or takes it out if it is in;
    empty space then changes nothing.
    """
    if add:
        return state if point is None else replace(state, selected=state.selected ^ {point})
    if point is None or state.selected == {point}:
        return replace(state, selected=frozenset())
    return replace(state, selected=frozenset({point}))


def move(state: ViewState, transformation: Callable[[GridLayout], GridLayout]) -> ViewState:
    """Transform the layout. The selection is kept: it is made of points,
    which move with the layout, so their rings and lines follow them."""
    return replace(state, layout=transformation(state.layout))


def key_point(key_points: tuple[Point, ...], char: str) -> Point | None:
    """The point a key selects, as clicking it would: "1" .. "n+1"; None
    for any other key."""
    if len(char) == 1 and char.isdigit() and 1 <= int(char) <= len(key_points):
        return key_points[int(char) - 1]
    return None

