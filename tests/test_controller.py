"""The controller's key -> point map."""

import pytest

from controller import click, key_points, pick
from layout import ArcSlot, GridSlot, build
from style import position
from view_state import ViewState

ORDERS = [2, 3, 5, 7]


@pytest.mark.parametrize("n", ORDERS)
def test_key_order(n):
    _, layout = build(n)
    keyed = [layout.slot_of(p) for p in key_points(layout)]
    assert keyed == [ArcSlot(m) for m in range(n)] + [ArcSlot(None)]


@pytest.mark.parametrize("n", ORDERS)
def test_pick_on_a_point(n):
    _, layout = build(n)
    for slot in layout.slots():
        x, y = position(slot, n)
        assert pick(layout, (x + 0.1, y - 0.1)) == layout.point_at(slot)


@pytest.mark.parametrize("n", ORDERS)
def test_pick_between_points_is_nothing(n):
    _, layout = build(n)
    x, y = position(GridSlot(0, 0), n)
    assert pick(layout, (x + 0.5, y + 0.5)) is None  # the middle of a grid cell
    assert pick(layout, (x - 3, y - 3)) is None  # far outside


def test_pick_after_a_move_finds_the_moved_point():
    _, layout = build(5)
    moved = layout.roll()
    assert pick(moved, position(GridSlot(0, 1), 5)) == layout.point_at(GridSlot(0, 0))


def test_click():
    _, layout = build(3)
    state = ViewState.initial(layout)
    selected = click(state, 4)
    assert selected.selected == 4
    assert click(selected, 7).selected == 7  # another point
    assert click(selected, 4).selected is None  # the same point again
    assert click(selected, None).selected is None  # empty space
    assert click(state, None) == state
