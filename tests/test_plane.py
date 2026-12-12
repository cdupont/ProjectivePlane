"""The built structure is a projective plane of the given order."""

from itertools import combinations

import pytest

from layout import build

ORDERS = [2, 3, 5, 7]


@pytest.mark.parametrize("n", ORDERS)
def test_counts(n):
    plane, _ = build(n)
    assert len(plane.points) == n * n + n + 1
    assert len(plane.lines) == n * n + n + 1
    assert all(len(line) == n + 1 for line in plane.lines)
    assert all(line <= set(plane.points) for line in plane.lines)


@pytest.mark.parametrize("n", ORDERS)
def test_two_lines_meet_in_one_point(n):
    plane, _ = build(n)
    assert all(len(l1 & l2) == 1 for l1, l2 in combinations(plane.lines, 2))


@pytest.mark.parametrize("n", ORDERS)
def test_two_points_lie_on_one_line(n):
    plane, _ = build(n)
    for p, q in combinations(plane.points, 2):
        assert sum(p in line and q in line for line in plane.lines) == 1


@pytest.mark.parametrize("n", ORDERS)
def test_lines_through_a_point(n):
    plane, _ = build(n)
    for p in plane.points:
        lines = plane.lines_through(p)
        assert len(lines) == n + 1
        assert all(p in line for line in lines)
        assert all(l1 & l2 == {p} for l1, l2 in combinations(lines, 2))
