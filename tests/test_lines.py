"""How lines are drawn: through all their points, inside the grid, joined to the arc."""

import math

import pytest

from layout import ArcSlot, GridSlot, build
from style import ARROW_TIP, EDGE_CLEARANCE, arrowhead, drawn_slope, lead_in, line_path, position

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
            if line == frozenset(layout.arc):
                continue
            drawn = vertices(line_path(layout, line))
            for p in line:
                x, y = position(layout.slot_of(p), n)
                assert (round(x, 9), round(y, 9)) in drawn


@pytest.mark.parametrize("n", ORDERS)
def test_exactly_one_line_is_drawn_as_the_arc(n):
    plane, moved = layouts(n)
    for layout in moved:
        arc_lines = [line for line in plane.lines if line_path(layout, line) == []]
        assert arc_lines == [frozenset(layout.arc)]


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
            # from a grid point of the line, the nearest to the arc point (there may be a tie)
            grid = [position(layout.slot_of(p), n) for p in line if isinstance(layout.slot_of(p), GridSlot)]
            assert curve[0] in grid
            assert math.isclose(math.dist(curve[0], curve[-1]),
                                min(math.dist(xy, curve[-1]) for xy in grid))


def test_drawn_slope():
    assert [drawn_slope(m, 5) for m in range(5)] == [0, 1, 2, -2, -1]
    assert [drawn_slope(m, 2) for m in range(2)] == [0, 1]


@pytest.mark.parametrize("n", ORDERS)
def test_wraps_stop_short_of_the_edge_with_an_arrow(n):
    plane, moved = layouts(n)
    edge = n / 2

    def inside_by(xy, towards):
        """How far xy is from the nearer of the top and bottom edges, along the line."""
        return (edge - abs(xy[1])) / abs(math.sin(direction_of(xy, towards)))

    for layout in moved:
        for line in plane.lines:
            *grid_pieces, join_piece = line_path(layout, line) or [None]
            if join_piece is None:
                continue
            assert not join_piece.arrow and not join_piece.dots
            for i, piece in enumerate(grid_pieces):
                if not piece.arrow:
                    continue
                before, last = piece.points[-2:]
                # going out: stops short of the edge, leaving room for the arrowhead
                assert math.isclose(inside_by(last, before), EDGE_CLEARANCE)
                tip = arrowhead(before, last)[0]
                assert abs(tip[1]) < edge
                # coming back in: as far inside the opposite edge, in the same direction...
                first, after = grid_pieces[i + 1].points[:2]
                assert math.isclose(inside_by(first, after), EDGE_CLEARANCE)
                assert (first[1] > 0) != (last[1] > 0)
                assert math.isclose(direction_of(before, last), direction_of(first, after))
                # ...led in by dots, between the edge and the line
                assert grid_pieces[i + 1].dots
                for dot in lead_in(first, after):
                    assert abs(first[1]) < abs(dot[1]) < edge
            assert not grid_pieces[-1].arrow
            # only pieces coming back in have dots: every piece but the first
            assert not grid_pieces[0].dots
            assert all(piece.dots for piece in grid_pieces[1:])


def test_a_wrapping_line_has_an_arrow():
    plane, layout = build(5)
    # slope 2 through (0, 0): (1, 2), (2, 4), then wraps to (3, 1)
    line = next(l for l in plane.lines
                if {layout.point_at(GridSlot(0, 0)), layout.point_at(GridSlot(2, 4))} <= l)
    assert [p.arrow for p in line_path(layout, line)].count(True) >= 1


def test_arrowhead_starts_where_the_line_stops():
    start, end = (0.0, 0.0), (1.0, 2.0)
    tip, left, right = arrowhead(start, end)
    base = ((left[0] + right[0]) / 2, (left[1] + right[1]) / 2)
    # the middle of the base is where the line stops...
    assert math.dist(base, end) < 1e-12
    # ...and the tip one arrowhead further along the line
    assert math.isclose(math.dist(base, tip), ARROW_TIP)
    assert math.isclose(direction_of(base, tip), direction_of(start, end))
    # the base is square to the line
    bx, by = right[0] - left[0], right[1] - left[1]
    assert math.isclose(bx * (end[0] - start[0]) + by * (end[1] - start[1]), 0, abs_tol=1e-12)


def test_lead_in_dots_lie_on_the_line_behind_its_start():
    start, towards = (0.5, -2.5), (1.0, -1.5)  # a line coming in through the bottom edge
    dots = lead_in(start, towards)
    assert len(dots) >= 2
    for dot in dots:
        # on the line, behind the start: outside the grid
        assert math.isclose(direction_of(dot, start), direction_of(start, towards))
        assert dot[1] < start[1]
    # no longer than an arrowhead
    assert math.isclose(max(math.dist(dot, start) for dot in dots), ARROW_TIP)
