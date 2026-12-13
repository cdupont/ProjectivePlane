"""Icons, colours and slot positions."""

import math

import pytest

from controller import key_points
from layout import ArcSlot, GridSlot, build
from style import COLOURS, ICONS, arc_angle, arc_radius, arc_span, colours, drawn_slope, icon, position, positions, travel_angle

ORDERS = [2, 3, 5, 7]
DEJAVU = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def test_enough_distinct_icons():
    assert len(ICONS) >= 7 * 7 + 7 + 1
    assert len(set(ICONS)) == len(ICONS)


def test_icons_are_in_the_font():
    ttlib = pytest.importorskip("fontTools.ttLib")
    try:
        cmap = ttlib.TTFont(DEJAVU).getBestCmap()
    except FileNotFoundError:
        pytest.skip("DejaVu Sans not installed")
    assert [c for c in ICONS if ord(c) not in cmap] == []


@pytest.mark.parametrize("n", ORDERS)
def test_every_point_has_its_own_icon(n):
    plane, _ = build(n)
    assert len({icon(p) for p in plane.points}) == len(plane.points)


@pytest.mark.parametrize("n", ORDERS)
def test_every_key_point_has_its_own_colour(n):
    _, layout = build(n)
    keys = key_points(layout)
    by_point = colours(keys)
    assert set(by_point) == set(keys)
    assert len(set(by_point.values())) == len(keys)
    assert len(COLOURS) >= n + 1


@pytest.mark.parametrize("n", ORDERS)
def test_grid_positions(n):
    _, layout = build(n)
    grid = {s: position(s, n) for s in layout.slots() if isinstance(s, GridSlot)}
    xs = [p[0] for p in grid.values()]
    ys = [p[1] for p in grid.values()]
    assert grid[GridSlot(0, 0)] == (min(xs), min(ys))  # bottom-left
    assert math.isclose(sum(xs), 0, abs_tol=1e-9) and math.isclose(sum(ys), 0, abs_tol=1e-9)
    assert grid[GridSlot(1, 0)][0] - grid[GridSlot(0, 0)][0] == 1


@pytest.mark.parametrize("n", ORDERS)
def test_arc_positions(n):
    _, layout = build(n)
    half_diagonal = (n - 1) / 2 * math.sqrt(2)
    for slot in layout.slots():
        if isinstance(slot, ArcSlot):
            x, y = position(slot, n)
            assert math.isclose(math.hypot(x, y), arc_radius(n))
            assert arc_radius(n) > half_diagonal
            assert math.isclose(math.atan2(y, x), arc_angle(slot.slope, n))


@pytest.mark.parametrize("n", ORDERS)
def test_arc_angles(n):
    # each arc point sits where its lines point, as drawn
    for m in range(n):
        assert math.isclose(math.tan(arc_angle(m, n)), drawn_slope(m, n), abs_tol=1e-9)
    assert arc_angle(None, n) == math.pi / 2
    assert math.isclose(math.degrees(arc_angle(1, n)), 45)
    if n > 2:
        assert math.isclose(math.degrees(arc_angle(n - 1, n)), -45)  # slope -1: bottom right
    start, end = arc_span(n)
    assert all(start <= arc_angle(m, n) <= end for m in [*range(n), None])


@pytest.mark.parametrize("n", ORDERS)
def test_positions_are_distinct(n):
    _, layout = build(n)
    pos = positions(layout)
    assert sorted(pos) == list(range(n * n + n + 1))  # one position per point
    assert len(set(pos.values())) == len(pos)


def test_travel_angle():
    n = 5
    # along the arc: from slope 2 (above horizontal) to slope 3 (drawn -2, below), clockwise
    assert math.isclose(travel_angle(ArcSlot(2), ArcSlot(3), n), -2 * math.atan(2))
    assert math.isclose(travel_angle(ArcSlot(0), ArcSlot(None), n), math.pi / 2)
    # into or out of the grid, or within it: straight
    assert travel_angle(GridSlot(0, 0), ArcSlot(1), n) == 0
    assert travel_angle(GridSlot(0, 0), GridSlot(0, 1), n) == 0
