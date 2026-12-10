"""Builds the Manim objects for a view: one icon per point, and the arc.

Animation comes later; for now the renderer draws a single, static view.
"""

import numpy as np
from manim import GREY, WHITE, Arc, Mobject, Text, VGroup, config

from layout import GridLayout
from plane import Point
from style import arc_radius, colours, icon, position

FONT = "DejaVu Sans"  # the font the icons were checked against
# asks for the plain-glyph form of a symbol: without it, Pango draws some
# (⚓, ⚡, ☕, ...) as colour emoji images, which Manim cannot load
TEXT_STYLE = "\uFE0E"
MARGIN = 0.9  # fraction of the frame the picture may fill
ICON_SIZE = 0.55  # an icon's largest side, in grid spacings
ARC_COLOUR = GREY


class Renderer:
    def __init__(self, layout: GridLayout, key_points: tuple[Point, ...]):
        self.order = layout.order
        self._fit_to_frame(layout)
        self.colours = colours(key_points)
        self.icons: dict[Point, Mobject] = {}
        for slot in layout.slots():
            point = layout.point_at(slot)
            mob = self._icon(point)
            mob.move_to(self.to_scene(position(slot, self.order)))
            self.icons[point] = mob
        self.arc = Arc(
            radius=arc_radius(self.order) * self.scale,
            start_angle=0,
            angle=np.pi / 2,
            arc_center=self.to_scene((0, 0)),
            color=ARC_COLOUR,
            stroke_width=2,
        )

    def mobject(self) -> VGroup:
        """Everything to add to the scene; the arc is behind the icons."""
        return VGroup(self.arc, *self.icons.values())

    def to_scene(self, xy: tuple[float, float]) -> np.ndarray:
        """A position in grid spacings -> a point in the scene."""
        x, y = xy
        return np.array([(x - self.centre[0]) * self.scale, (y - self.centre[1]) * self.scale, 0.0])

    def colour(self, point: Point) -> str:
        """A key point's own colour; white for the others."""
        return self.colours.get(point, WHITE)

    def _fit_to_frame(self, layout: GridLayout) -> None:
        """Scale and centre the grid and arc to fill the frame.

        Depends only on the order, not on where the points are, so the
        picture never jumps when points move.
        """
        xs, ys = zip(*(position(slot, self.order) for slot in layout.slots()))
        pad = ICON_SIZE  # room for the icons on the edges
        width = max(xs) - min(xs) + pad
        height = max(ys) - min(ys) + pad
        self.scale = MARGIN * min(config.frame_width / width, config.frame_height / height)
        self.centre = ((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2)

    def _icon(self, point: Point) -> Mobject:
        mob = Text(icon(point) + TEXT_STYLE, font=FONT, color=self.colour(point))
        mob.scale(ICON_SIZE * self.scale / max(mob.width, mob.height))
        return mob
