"""The static view: icons in place, coloured, inside the frame."""

import numpy as np
import pytest
from manim import WHITE, ManimColor, config

from controller import key_points
from layout import GridSlot, build
from renderer import KEY_LINE_COLOUR, Renderer
from view_state import ViewState
from style import COLOURS, position

ORDERS = [2, 5, 7]


@pytest.fixture(scope="module", params=ORDERS)
def view(request):
    plane, layout = build(request.param)
    return layout, Renderer(plane, layout, key_points(layout))


def test_one_icon_per_point(view):
    layout, renderer = view
    n = layout.order
    assert sorted(renderer.icons) == list(range(n * n + n + 1))


def test_icons_sit_on_their_slots(view):
    layout, renderer = view
    for slot in layout.slots():
        mob = renderer.icons[layout.point_at(slot)]
        expected = renderer.to_scene(position(slot, layout.order))
        assert np.allclose(mob.get_center(), expected)


def glyph_colour(mob):
    return mob[0].get_fill_color()  # a Text's colour is on its glyphs


def test_icons_are_drawn(view):
    _, renderer = view
    for point, mob in renderer.icons.items():
        assert len(mob) > 0 and mob.width > 0, f"icon of point {point} is empty"


def test_colours(view):
    layout, renderer = view
    for k, point in enumerate(layout.arc):
        assert glyph_colour(renderer.icons[point]) == ManimColor(COLOURS[k])
    for column in layout.grid:
        for point in column:
            assert glyph_colour(renderer.icons[point]) == ManimColor(WHITE)


def test_everything_fits_in_the_frame(view):
    _, renderer = view
    group = renderer.mobject()
    assert group.width <= config.frame_width
    assert group.height <= config.frame_height


def test_icons_do_not_overlap(view):
    _, renderer = view
    centres = [mob.get_center() for mob in renderer.icons.values()]
    size = max(max(mob.width, mob.height) for mob in renderer.icons.values())
    for i, a in enumerate(centres):
        for b in centres[i + 1:]:
            assert np.linalg.norm(a - b) > size


def test_no_selection_draws_nothing(view):
    layout, renderer = view
    assert len(renderer.selection(ViewState.initial(layout))) == 0


def test_selection_draws_the_lines_through_the_point(view):
    layout, renderer = view
    n = layout.order
    point = layout.point_at(GridSlot(0, 0))
    group = renderer.selection(ViewState(layout=layout, selected=point))
    *lines, ring = group
    assert len(lines) == n + 1
    assert np.allclose(ring.get_center(), renderer.icons[point].get_center())


def test_line_colours(view):
    layout, renderer = view
    key_line = frozenset(layout.arc)
    assert renderer.line_colour(key_line) == KEY_LINE_COLOUR
    for k, key in enumerate(layout.arc):
        for line in renderer.plane.lines_through(key):
            if line != key_line:
                assert renderer.line_colour(line) == COLOURS[k]


def test_selection_builds_with_the_opengl_renderer():
    # the live window uses OpenGL, whose mobjects differ from Cairo's. Set
    # the renderer as the command line does: that also swaps Manim's classes
    previous = config.renderer
    config.renderer = "opengl"
    try:
        plane, layout = build(5)
        renderer = Renderer(plane, layout, key_points(layout))
        point = layout.point_at(GridSlot(1, 2))
        group = renderer.selection(ViewState(layout=layout, selected=point))
        assert len(group) == 5 + 1 + 1  # the lines and the ring
    finally:
        config.renderer = previous
