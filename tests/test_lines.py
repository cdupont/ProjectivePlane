"""How lines are drawn: through all their points, inside the grid, joined to the arc."""

import math

import pytest

from layout import ArcSlot, GridSlot, build
from style import drawn_slope, is_arc_line, line_path, position

ORDERS = [2, 3, 5, 7]


def layouts(n):
    """The starting layout and a few moved ones, including the projective swap."""
    plane, start = build(n)
    return plane, [start, start.shear(), start.projective_swap(), start.transpose().roll().projective_swap()]


def vertices(path):
    return {(round(x, 9), round(y, 9)) for piece in path for x, y in piece.points}


@pytest.mark.parametrize("n", ORDERS)
def test_every_line_passes_through_its_points(n):
    plane, moved = layouts(n)
    for layout in moved:
        for line in plane.lines:
            if is_arc_line(layout, line):
                continue
            drawn = vertices(line_path(layout, line))
            for p in line:
                x, y = position(layout.slot_of(p), n)
                assert (round(x, 9), round(y, 9)) in drawn


@pytest.mark.parametrize("n", ORDERS)
def test_exactly_one_line_is_drawn_as_the_arc(n):
    plane, moved = layouts(n)
    for layout in moved:
        arc_lines = [line for line in plane.lines if is_arc_line(layout, line)]
        assert arc_lines == [frozenset(layout.arc)]
        assert line_path(layout, arc_lines[0]) == []


@pytest.mark.parametrize("n", ORDERS)
def test_grid_pieces_stay_inside_the_grid(n):
    plane, moved = layouts(n)
    edge = n / 2  # the grid's edges, half a spacing outside its points
    for layout in moved:
        for line in plane.lines:
            *grid_pieces, _join = line_path(layout, line) or [None]
            for piece in grid_pieces:
                for x, y in piece.points:
                    assert -edge - 1e-9 <= x <= edge + 1e-9 and -edge - 1e-9 <= y <= edge + 1e-9


@pytest.mark.parametrize("n", ORDERS)
def test_last_piece_joins_the_arc_point(n):
    plane, moved = layouts(n)
    for layout in moved:
        for line in plane.lines:
            path = line_path(layout, line)
            if not path:
                continue
            slots = [layout.slot_of(p) for p in line]
            (arc,) = [s for s in slots if isinstance(s, ArcSlot)]
            grid = [position(s, n) for s in slots if isinstance(s, GridSlot)]
            join_curve = path[-1].points
            start, end = join_curve[0], join_curve[-1]
            assert math.dist(end, position(arc, n)) < 1e-9
            assert any(math.dist(start, xy) < 1e-9 for xy in grid)


def direction_of(a, b):
    return math.atan2(b[1] - a[1], b[0] - a[0])


@pytest.mark.parametrize("n", ORDERS)
def test_join_continues_the_line_without_a_break(n):
    plane, moved = layouts(n)
    for layout in moved:
        for line in plane.lines:
            path = line_path(layout, line)
            if not path:
                continue
            (arc,) = [layout.slot_of(p) for p in line if isinstance(layout.slot_of(p), ArcSlot)]
            expected = math.pi / 2 if arc.slope is None else math.atan(drawn_slope(arc.slope, n))
            curve = path[-1].points
            # leaves its grid point along the line's direction (sampled, so not exactly)
            assert math.isclose(direction_of(curve[0], curve[1]), expected, abs_tol=0.15)
            # from the line's grid point nearest the arc point
            grid = [position(layout.slot_of(p), n) for p in line if isinstance(layout.slot_of(p), GridSlot)]
            assert curve[0] == min(grid, key=lambda xy: math.dist(xy, curve[-1]))


def test_drawn_slope():
    assert [drawn_slope(m, 5) for m in range(5)] == [0, 1, 2, -2, -1]
    assert [drawn_slope(m, 2) for m in range(2)] == [0, 1]


@pytest.mark.parametrize("n", ORDERS)
def test_wraps_are_dashed_up_to_the_edge(n):
    plane, moved = layouts(n)
    edge = n / 2
    on_edge = lambda xy: math.isclose(abs(xy[1]), edge)
    for layout in moved:
        for line in plane.lines:
            *grid_pieces, join_piece = line_path(layout, line) or [None]
            if join_piece is None:
                continue
            assert not join_piece.dashed
            grid = {(round(x, 9), round(y, 9)) for x, y in
                    (position(layout.slot_of(p), n) for p in line
                     if isinstance(layout.slot_of(p), GridSlot))}
            for piece in grid_pieces:
                ends = [piece.points[0], piece.points[-1]]
                if piece.dashed:
                    # one end on the top or bottom edge, the other on a point of the line
                    assert sum(map(on_edge, ends)) == 1
                    other = next(e for e in ends if not on_edge(e))
                    assert (round(other[0], 9), round(other[1], 9)) in grid
                else:
                    assert not any(on_edge(xy) for xy in piece.points)
            # dashed pieces come in pairs: leaving the grid, then coming back
            assert sum(piece.dashed for piece in grid_pieces) % 2 == 0


def test_a_wrapping_line_has_dashes():
    plane, layout = build(5)
    # slope 2 through (0, 0): (1, 2), (2, 4), then wraps to (3, 1)
    line = next(l for l in plane.lines
                if {layout.point_at(GridSlot(0, 0)), layout.point_at(GridSlot(2, 4))} <= l)
    assert [p.dashed for p in line_path(layout, line)].count(True) >= 2
