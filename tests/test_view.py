"""The static view: icons in place, coloured, inside the frame."""

import math

import numpy as np
from manim.utils.paths import path_along_arc
import pytest
from manim import WHITE, ManimColor, config

from controller import key_points
from layout import GridSlot, build
from view import KEY_LINE_COLOUR, View
from view_state import ViewState
from style import COLOURS, position, travel_angle

ORDERS = [2, 5, 7]


@pytest.fixture(scope="module", params=ORDERS)
def view(request):
    plane, layout = build(request.param)
    return layout, View(plane, layout, key_points(layout))


def test_one_icon_per_point(view):
    layout, drawing = view
    n = layout.order
    assert sorted(drawing.icons) == list(range(n * n + n + 1))


def test_icons_sit_on_their_slots(view):
    layout, drawing = view
    for slot in layout.slots():
        mob = drawing.icons[layout.point_at(slot)]
        expected = drawing.to_scene(position(slot, layout.order))
        assert np.allclose(mob.get_center(), expected)


def glyph_colour(mob):
    return mob[0].get_fill_color()  # a Text's colour is on its glyphs


def test_icons_are_drawn(view):
    _, drawing = view
    for point, mob in drawing.icons.items():
        assert len(mob) > 0 and mob.width > 0, f"icon of point {point} is empty"


def test_colours(view):
    layout, drawing = view
    for k, point in enumerate(key_points(layout)):
        assert glyph_colour(drawing.icons[point]) == ManimColor(COLOURS[k])
    for column in layout.grid:
        for point in column:
            assert glyph_colour(drawing.icons[point]) == ManimColor(WHITE)


def test_everything_fits_in_the_frame(view):
    _, drawing = view
    group = drawing.mobject()
    assert group.width <= config.frame_width
    assert group.height <= config.frame_height


def test_icons_do_not_overlap(view):
    _, drawing = view
    centres = [mob.get_center() for mob in drawing.icons.values()]
    size = max(max(mob.width, mob.height) for mob in drawing.icons.values())
    for i, a in enumerate(centres):
        for b in centres[i + 1:]:
            assert np.linalg.norm(a - b) > size


def test_no_selection_draws_nothing(view):
    layout, drawing = view
    assert len(drawing.selection(ViewState.initial(layout))) == 0


def test_selection_draws_the_lines_through_the_point(view):
    layout, drawing = view
    n = layout.order
    for point in (layout.point_at(GridSlot(0, 0)), key_points(layout)[0]):  # clicked, or by its key
        group = drawing.selection(ViewState(layout=layout, selected=frozenset({point})))
        *lines, ring = group
        assert len(lines) == n + 1
        assert np.allclose(ring.get_center(), drawing.icons[point].get_center())


def test_selection_of_two_points(view):
    layout, drawing = view
    n = layout.order
    a, b = layout.point_at(GridSlot(0, 0)), layout.point_at(GridSlot(1, 1))
    group = drawing.selection(ViewState(layout=layout, selected=frozenset({a, b})))
    # the two points share one line, drawn once; a ring around each
    *lines, ring_a, ring_b = group
    assert len(lines) == 2 * (n + 1) - 1
    centres = {tuple(np.round(r.get_center(), 6)) for r in (ring_a, ring_b)}
    assert centres == {tuple(np.round(drawing.icons[p].get_center(), 6)) for p in (a, b)}


def test_targets_follow_the_layout(view):
    layout, drawing = view
    rolled = layout.roll()
    targets = drawing.targets(rolled)
    for slot in rolled.slots():
        point = rolled.point_at(slot)
        assert np.allclose(targets[point], drawing.to_scene(position(slot, layout.order)))
    # roll leaves the arc where it is
    for point in layout.arc:
        assert np.allclose(targets[point], drawing.icons[point].get_center())


def test_points_at_infinity_travel_along_the_arc(view):
    layout, drawing = view
    sheared = layout.shear()
    centre = drawing.to_scene((0, 0))
    radius = np.linalg.norm(drawing.targets(layout)[layout.arc[0]] - centre)
    for point in layout.arc:
        start, end = drawing.targets(layout)[point], drawing.targets(sheared)[point]
        angle = travel_angle(layout.slot_of(point), sheared.slot_of(point), layout.order)
        halfway = path_along_arc(angle)(np.array([start]), np.array([end]), 0.5)[0]
        # halfway through its move, a point at infinity is still on the arc's circle
        assert math.isclose(np.linalg.norm(halfway - centre), radius, rel_tol=1e-9)
    # only the icons that move are animated: shear keeps the left column and vertical
    assert len(drawing.moves(layout, sheared)) == len(layout.slots()) - layout.order - 1


def test_line_colours(view):
    layout, drawing = view
    key_line = frozenset(layout.arc)
    assert drawing.line_colour(key_line) == KEY_LINE_COLOUR
    for k, key in enumerate(key_points(layout)):
        for line in drawing.plane.lines_through(key):
            if line != key_line:
                assert drawing.line_colour(line) == COLOURS[k]


def test_selection_builds_with_the_opengl_renderer():
    # the live window uses OpenGL, whose mobjects differ from Cairo's. Set
    # the renderer as the command line does: that also swaps Manim's classes
    previous = config.renderer
    config.renderer = "opengl"
    try:
        plane, layout = build(5)
        drawing = View(plane, layout, key_points(layout))
        point = layout.point_at(GridSlot(1, 2))
        group = drawing.selection(ViewState(layout=layout, selected=frozenset({point})))
        assert len(group) == 5 + 1 + 1  # the lines and the ring
    finally:
        config.renderer = previous
