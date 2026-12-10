"""The layout: slots, coordinates, keys, and the initial view state."""

import pytest

from layout import ArcSlot, GridSlot, build
from view_state import ViewState

ORDERS = [2, 3, 5, 7]


@pytest.mark.parametrize("n", ORDERS)
def test_slots(n):
    _, layout = build(n)
    grid = [s for s in layout.slots if isinstance(s, GridSlot)]
    arc = [s for s in layout.slots if isinstance(s, ArcSlot)]
    assert {(s.x, s.y) for s in grid} == {(x, y) for x in range(n) for y in range(n)}
    assert [s.slope for s in arc] == [*range(n), None]
    assert len(set(layout.slots)) == n * n + n + 1


@pytest.mark.parametrize("n", ORDERS)
def test_coordinates_are_distinct_projective_points(n):
    _, layout = build(n)
    coords = [layout.coordinates(s) for s in layout.slots]
    assert len(set(coords)) == len(coords)
    # canonical form: the first nonzero of (z, x, y) is 1
    for x, y, z in coords:
        lead = next(c for c in (z, x, y) if c)
        assert lead == 1


@pytest.mark.parametrize("n", ORDERS)
def test_arc_is_the_line_at_infinity(n):
    plane, layout = build(n)
    at_infinity = {i for i, s in enumerate(layout.slots) if layout.coordinates(s)[2] == 0}
    assert at_infinity == {i for i, s in enumerate(layout.slots) if isinstance(s, ArcSlot)}
    assert frozenset(at_infinity) in plane.lines


@pytest.mark.parametrize("n", ORDERS)
def test_key_order(n):
    _, layout = build(n)
    keyed = [layout.slots[p] for p in layout.key_points]  # initial placement: id = slot
    assert keyed == [ArcSlot(m) for m in range(n)] + [ArcSlot(None)]


@pytest.mark.parametrize("n", [1, 4, 6, 9])
def test_order_must_be_prime(n):
    with pytest.raises(ValueError):
        build(n)


@pytest.mark.parametrize("n", ORDERS)
def test_initial_view_state(n):
    _, layout = build(n)
    state = ViewState.initial(layout)
    assert sorted(state.placement) == list(range(len(layout.slots)))
    assert state.selected is None and state.toggled == frozenset()
