"""The controller: what keys and clicks select or move."""

import pytest

from controller import MOVES, RESET, STRAIGHT, click, help_line, key_point, key_points, move, pick
from layout import ArcSlot, GridLayout, GridSlot, build
from style import position
from view_state import ViewState

ORDERS = [2, 3, 5, 7]


@pytest.mark.parametrize("n", ORDERS)
def test_key_order(n):
    _, layout = build(n)
    keyed = [layout.slot_of(p) for p in key_points(layout)]
    # every arc point, from the top of the screen to the bottom
    assert sorted(keyed, key=str) == sorted([ArcSlot(m) for m in range(n)] + [ArcSlot(None)], key=str)
    heights = [position(slot, n)[1] for slot in keyed]
    assert heights == sorted(heights, reverse=True)
    assert keyed[0] == ArcSlot(None)  # vertical, at the top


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
    assert selected.selected == {4}
    assert click(selected, 7).selected == {7}  # another point
    assert click(selected, 4).selected == set()  # the same point again
    assert click(selected, None).selected == set()  # empty space
    assert click(state, None) == state


def test_shift_click_adds_and_removes():
    _, layout = build(3)
    state = click(ViewState.initial(layout), 4)
    both = click(state, 7, add=True)
    assert both.selected == {4, 7}
    assert click(both, 4, add=True).selected == {7}  # taken out again
    assert click(both, None, add=True) == both  # empty space: no change
    # without Shift, a click goes back to a single point, or clears
    assert click(both, 7).selected == {7}
    assert click(both, None).selected == set()


@pytest.mark.parametrize("n", ORDERS)
def test_number_keys(n):
    _, layout = build(n)
    keys = key_points(layout)
    assert key_point(keys, "1") == layout.point_at(ArcSlot(None))  # vertical, at the top
    assert key_point(keys, str(n + 1)) == keys[-1]  # the bottom one
    for char in ("0", str(n + 2), "a", "q", " "):
        assert key_point(keys, char) is None


def test_key_order_for_order_5():
    _, layout = build(5)
    # drawn slopes from the top: vertical, 2, 1, 0, -1 (slope 4), -2 (slope 3)
    assert [layout.slot_of(p).slope for p in key_points(layout)] == [None, 2, 1, 0, 4, 3]


def test_move_keys():
    assert MOVES == {
        "r": GridLayout.roll,
        "s": GridLayout.shear,
        "t": GridLayout.transpose,
        "p": GridLayout.projective_swap,
    }


@pytest.mark.parametrize("n", ORDERS)
def test_move_keeps_the_selection(n):
    _, layout = build(n)
    point = layout.point_at(GridSlot(0, 0))
    state = click(ViewState.initial(layout), point)
    rolled = move(state, MOVES["r"])
    assert rolled.layout == layout.roll()
    assert rolled.selected == {point}
    assert rolled.layout.slot_of(point) == GridSlot(0, 1)
    for _ in range(n - 1):
        rolled = move(rolled, MOVES["r"])
    assert rolled == state  # n rolls return to the start


@pytest.mark.parametrize("n", ORDERS)
def test_shear_moves_the_arc_and_keeps_the_keys(n):
    _, layout = build(n)
    keys = key_points(layout)
    key = keys[-1]  # the bottom point at infinity
    state = click(ViewState.initial(layout), key)
    sheared = move(state, MOVES["s"])
    # the selected point at infinity moved one slope on, and is still selected
    m = layout.slot_of(key).slope
    assert sheared.layout.slot_of(key) == ArcSlot((m + 1) % n)
    assert sheared.selected == {key}
    # its key still selects it: keys belong to points, not slots
    assert key_point(keys, str(n + 1)) == key


@pytest.mark.parametrize("n", ORDERS)
def test_transpose_twice_is_the_start(n):
    _, layout = build(n)
    point = layout.point_at(GridSlot(1, 0))
    state = click(ViewState.initial(layout), point)
    once = move(state, MOVES["t"])
    assert once.layout.slot_of(point) == GridSlot(0, 1)
    assert once.selected == {point}
    assert move(once, MOVES["t"]) == state


@pytest.mark.parametrize("n", ORDERS)
def test_reset_key_is_free(n):
    _, layout = build(n)
    # 0 is neither a move nor a point key
    assert RESET not in MOVES
    assert key_point(key_points(layout), RESET) is None


def test_only_transpose_moves_points_at_infinity_straight():
    assert STRAIGHT == {GridLayout.transpose}


@pytest.mark.parametrize("n", [2, 5, 7])
def test_help_line_lists_every_key(n):
    line = help_line(n)
    assert f"1–{n + 1} select" in line
    assert "Shift adds" in line
    for char in MOVES:
        assert f" {char} " in line
    assert "p projective swap" in line
    assert f"{RESET} reset" in line and "q quit" in line
