"""The static view: icons in place, coloured, inside the frame."""

import numpy as np
import pytest
from manim import WHITE, ManimColor, config

from controller import help_line, key_points
from layout import GridLayout, GridSlot, build
from view import KEY_LINE_COLOUR, View
from view_state import ViewState
from style import COLOURS, position, travel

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


def test_icons_slide_along_their_paths(view):
    layout, drawing = view
    swapped = layout.projective_swap()
    slide = drawing.moves(layout, swapped)
    point = layout.arc[0]
    icon = drawing.icons[point]
    path = travel(layout.slot_of(point), swapped.slot_of(point), layout.order)
    start = icon.get_center().copy()
    try:
        # halfway, each icon is on its path, in one piece
        width = icon.width
        slide.interpolate_mobject(0.5)
        assert np.allclose(icon.get_center(), drawing.to_scene(path(0.5)))
        assert np.isclose(icon.width, width)
        # at the end, every moving icon is in its new place
        slide.interpolate_mobject(1)
        targets = drawing.targets(swapped)
        assert all(np.allclose(drawing.icons[p].get_center(), targets[p]) for p in drawing.icons)
    finally:
        slide.interpolate_mobject(0)  # back where they were, for the other tests
    assert np.allclose(icon.get_center(), start)
    # only the icons that move are animated: shear keeps the left column and vertical
    assert len(drawing.moves(layout, layout.shear()).moving) == len(layout.slots()) - layout.order - 1
    assert drawing.moves(layout, layout) is None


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


def test_help_line_sits_below_the_picture(view):
    layout, drawing = view
    help = drawing.help(help_line(layout.order))
    lowest = min(icon.get_bottom()[1] for icon in drawing.icons.values())
    assert help.get_top()[1] < lowest
    assert help.get_bottom()[1] > -config.frame_height / 2
    assert help.width < config.frame_width


def test_from_scene_undoes_to_scene(view):
    _, drawing = view
    assert np.allclose(drawing.from_scene(drawing.to_scene((1.5, -2.0))), (1.5, -2.0))


def test_only_transpose_moves_points_at_infinity_straight(view):
    layout, drawing = view
    point = layout.arc[0]  # horizontal: shear and transpose both move it along the arc
    for move, along_arc in ((layout.shear, True), (layout.transpose, False)):
        new = move()
        path = travel(layout.slot_of(point), new.slot_of(point), layout.order, along_arc)
        slide = drawing.moves(layout, new, getattr(GridLayout, move.__name__))
        (_, slid), = [(i, p) for i, p in slide.moving if i is drawing.icons[point]]
        assert np.allclose(slid(0.5), drawing.to_scene(path(0.5)))
