"""The static view: icons in place, coloured, inside the frame."""

import numpy as np
import pytest
from manim import WHITE, ManimColor, config

from controller import key_points
from layout import build
from renderer import Renderer
from style import COLOURS, position

ORDERS = [2, 5, 7]


@pytest.fixture(scope="module", params=ORDERS)
def view(request):
    _, layout = build(request.param)
    return layout, Renderer(layout, key_points(layout))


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
