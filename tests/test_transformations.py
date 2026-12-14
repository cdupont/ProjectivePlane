"""Roll, shear, transpose and projective swap."""

from itertools import product

import pytest

import layout as layout_module
from layout import ArcSlot, GridLayout, GridSlot, build, coordinates, slot_at

ORDERS = [2, 3, 5, 7]
MOVES = ("roll", "shear", "transpose", "projective_swap")


def apply(layout: GridLayout, *moves: str) -> GridLayout:
    for move in moves:
        layout = getattr(layout, move)()
    return layout


def sends_lines_to_lines(plane, start: GridLayout, layout: GridLayout) -> bool:
    """Every line of the plane lands on the slots of a line of the grid.

    The slots of a grid line are those of a plane line in the starting
    layout, which is how the plane was built.
    """
    lines = set(plane.lines)
    return all(
        frozenset(start.point_at(layout.slot_of(p)) for p in line) in lines
        for line in plane.lines
    )


def moved(start: GridLayout, after: GridLayout, slot):
    """Where the point that started in `slot` is now."""
    return after.slot_of(start.point_at(slot))


# lines go to lines


@pytest.mark.parametrize("n", ORDERS)
@pytest.mark.parametrize("move", MOVES)
def test_each_move_sends_lines_to_lines(n, move):
    plane, start = build(n)
    assert sends_lines_to_lines(plane, start, apply(start, move))


@pytest.mark.parametrize("n", ORDERS)
def test_combined_moves_send_lines_to_lines(n):
    plane, start = build(n)
    for moves in product(MOVES, repeat=3):
        assert sends_lines_to_lines(plane, start, apply(start, *moves))


# orders: how many presses return to the start


@pytest.mark.parametrize("n", ORDERS)
@pytest.mark.parametrize("move,presses", [("roll", "n"), ("shear", "n"), ("transpose", 2), ("projective_swap", 2)])
def test_order(n, move, presses):
    _, start = build(n)
    k = n if presses == "n" else presses
    layout = start
    for i in range(1, k + 1):
        layout = apply(layout, move)
        assert (layout == start) == (i == k), f"{move} after {i} presses"


# what each move does


@pytest.mark.parametrize("n", ORDERS)
def test_roll(n):
    _, start = build(n)
    after = start.roll()
    for x, y in product(range(n), repeat=2):
        assert moved(start, after, GridSlot(x, y)) == GridSlot(x, (y + 1) % n)
    assert after.arc == start.arc


@pytest.mark.parametrize("n", ORDERS)
def test_shear(n):
    _, start = build(n)
    after = start.shear()
    for x, y in product(range(n), repeat=2):
        assert moved(start, after, GridSlot(x, y)) == GridSlot(x, (y + x) % n)
    for m in range(n):
        assert moved(start, after, ArcSlot(m)) == ArcSlot((m + 1) % n)
    assert moved(start, after, ArcSlot(None)) == ArcSlot(None)


@pytest.mark.parametrize("n", ORDERS)
def test_transpose(n):
    _, start = build(n)
    after = start.transpose()
    for x, y in product(range(n), repeat=2):
        assert moved(start, after, GridSlot(x, y)) == GridSlot(y, x)
    assert moved(start, after, ArcSlot(1)) == ArcSlot(1)
    assert moved(start, after, ArcSlot(0)) == ArcSlot(None)
    assert moved(start, after, ArcSlot(None)) == ArcSlot(0)
    for m in range(1, n):
        assert moved(start, after, ArcSlot(m)) == ArcSlot(pow(m, -1, n))


@pytest.mark.parametrize("n", ORDERS)
def test_projective_swap(n):
    _, start = build(n)
    after = start.projective_swap()
    for y in range(n):
        assert moved(start, after, GridSlot(0, y)) == ArcSlot(y)
        assert moved(start, after, ArcSlot(y)) == GridSlot(0, y)
    assert moved(start, after, ArcSlot(None)) == ArcSlot(None)
    for x, y in product(range(1, n), range(n)):
        inv = pow(x, -1, n)
        assert moved(start, after, GridSlot(x, y)) == GridSlot(inv, y * inv % n)


# slot_at inverts coordinates


@pytest.mark.parametrize("n", ORDERS)
def test_slot_at(n):
    _, layout = build(n)
    for slot in layout.slots():
        coords = coordinates(slot)
        for k in range(1, n):  # any nonzero scaling
            assert slot_at(tuple(k * c for c in coords), n) == slot
    with pytest.raises(ValueError):
        slot_at((0, 0, 0), n)


# generation: the moves reach every arrangement of the plane


def group_order(start: GridLayout, moves: tuple[str, ...]) -> int:
    """How many layouts the moves reach from the start.

    Searches plain tuples (the point in each slot) rather than layouts, for
    speed: each move is turned once into a permutation of slot indices.
    """
    slots = start.slots()
    index = {slot: i for i, slot in enumerate(slots)}
    perms = [
        [index[getattr(layout_module, f"{move}_slot")(slot, start.order)] for slot in slots]
        for move in moves
    ]
    first = tuple(start.point_at(slot) for slot in slots)
    seen = {first}
    frontier = [first]
    while frontier:
        next_frontier = []
        for state in frontier:
            for perm in perms:
                new = [0] * len(state)
                for i, j in enumerate(perm):
                    new[j] = state[i]
                new = tuple(new)
                if new not in seen:
                    seen.add(new)
                    next_frontier.append(new)
        frontier = next_frontier
    return len(seen)


def collineations(n: int) -> int:
    return n**3 * (n**3 - 1) * (n**2 - 1)


@pytest.mark.parametrize("n", [2, 3, pytest.param(5, marks=pytest.mark.slow)])
@pytest.mark.parametrize("moves", [MOVES, ("shear", "transpose", "projective_swap")])
def test_moves_reach_every_collineation(n, moves):
    _, start = build(n)
    assert group_order(start, moves) == collineations(n)
