"""The layout: grid and arc, lookups, coordinates, and the initial view state."""

import pytest

from layout import ArcSlot, GridLayout, GridSlot, build
from view_state import ViewState

ORDERS = [2, 3, 5, 7]


@pytest.mark.parametrize("n", ORDERS)
def test_shape(n):
    _, layout = build(n)
    assert len(layout.grid) == n and all(len(column) == n for column in layout.grid)
    assert len(layout.arc) == n + 1
    assert len(set(layout.slots())) == n * n + n + 1


@pytest.mark.parametrize("n", ORDERS)
def test_starting_numbering(n):
    _, layout = build(n)
    assert layout.point_at(GridSlot(0, 0)) == 0
    assert layout.point_at(GridSlot(1, 0)) == 1  # row by row from the bottom-left
    assert layout.point_at(GridSlot(0, 1)) == n
    assert layout.point_at(ArcSlot(0)) == n * n
    assert layout.point_at(ArcSlot(None)) == n * n + n


@pytest.mark.parametrize("n", ORDERS)
def test_point_at_and_slot_of_are_inverse(n):
    _, layout = build(n)
    for slot in layout.slots():
        assert layout.slot_of(layout.point_at(slot)) == slot


@pytest.mark.parametrize("n", ORDERS)
def test_coordinates_are_distinct_projective_points(n):
    _, layout = build(n)
    coords = [layout.coordinates(s) for s in layout.slots()]
    assert len(set(coords)) == len(coords)
    # canonical form: the first nonzero of (z, x, y) is 1
    for x, y, z in coords:
        assert next(c for c in (z, x, y) if c) == 1


@pytest.mark.parametrize("n", ORDERS)
def test_arc_is_the_line_at_infinity(n):
    plane, layout = build(n)
    at_infinity = {layout.point_at(s) for s in layout.slots() if layout.coordinates(s)[2] == 0}
    assert at_infinity == set(layout.arc)
    assert frozenset(layout.arc) in plane.lines


def test_rejects_a_repeated_point():
    _, layout = build(3)
    grid = list(map(list, layout.grid))
    grid[0][0] = grid[0][1]  # point 0 lost, point 3 twice
    with pytest.raises(ValueError, match="exactly once"):
        GridLayout(order=3, grid=tuple(map(tuple, grid)), arc=layout.arc)


def test_rejects_a_wrong_shape():
    _, layout = build(3)
    with pytest.raises(ValueError, match="arc"):
        GridLayout(order=3, grid=layout.grid, arc=layout.arc[:-1])
    with pytest.raises(ValueError, match="grid"):
        GridLayout(order=3, grid=layout.grid[:-1], arc=layout.arc)


def test_rejects_a_move_that_is_not_a_bijection():
    _, layout = build(3)
    with pytest.raises(ValueError, match="exactly once"):
        layout._moved(lambda slot, n: ArcSlot(None))


@pytest.mark.parametrize("n", [1, 4, 6, 9])
def test_order_must_be_prime(n):
    with pytest.raises(ValueError):
        build(n)


@pytest.mark.parametrize("n", ORDERS)
def test_initial_view_state(n):
    _, layout = build(n)
    state = ViewState.initial(layout)
    assert state.layout is layout
    assert state.selected is None and state.toggled == frozenset()
