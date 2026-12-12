"""Builds the Manim objects for a view: icons, the arc, and the lines.

Animation comes later; for now views are swapped instantly.
"""

import math

import numpy as np
from manim import GREY, WHITE, YELLOW, Arc, Circle, DashedVMobject, Mobject, Text, VGroup, VMobject, config

from manim.mobject.opengl.opengl_compatibility import ConvertToOpenGL

from layout import GridLayout
from plane import Line, Point, ProjectivePlane
from style import arc_radius, arc_span, colours, icon, is_arc_line, line_path, position
from view_state import ViewState

FONT = "DejaVu Sans"  # the font the icons were checked against
# asks for the plain-glyph form of a symbol: without it, Pango draws some
# (⚓, ⚡, ☕, ...) as colour emoji images, which Manim cannot load
TEXT_STYLE = "\uFE0E"
MARGIN = 0.9  # fraction of the frame the picture may fill
ICON_SIZE = 0.55  # an icon's largest side, in grid spacings
ARC_COLOUR = GREY
KEY_LINE_COLOUR = GREY  # the line made of the key points
LINE_WIDTH = 4
DASHES_PER_SPACING = 5  # how many dashes a dashed piece one grid spacing long has
RING_COLOUR = YELLOW  # around the selected point
RING_SIZE = 0.8  # the ring's diameter, in grid spacings


class Polyline(VMobject, metaclass=ConvertToOpenGL):
    """A line through a list of points.

    A plain VMobject breaks the OpenGL renderer: Manim only swaps in its
    OpenGL counterpart for classes declared with this metaclass, as its
    own shapes are.
    """


class Renderer:
    def __init__(self, plane: ProjectivePlane, layout: GridLayout, key_points: tuple[Point, ...]):
        self.plane = plane
        self.order = layout.order
        self.key_points = frozenset(key_points)
        self._fit_to_frame(layout)
        self.colours = colours(key_points)
        self.icons: dict[Point, Mobject] = {}
        for slot in layout.slots():
            point = layout.point_at(slot)
            mob = self._icon(point)
            mob.move_to(self.to_scene(position(slot, self.order)))
            self.icons[point] = mob
        self.arc = self._arc(ARC_COLOUR, stroke_width=2)

    def mobject(self) -> VGroup:
        """Everything to add to the scene; the arc is behind the icons."""
        return VGroup(self.arc, *self.icons.values())

    def selection(self, state: ViewState) -> VGroup:
        """The selected point's ring and the lines through it; empty if none."""
        if state.selected is None:
            return VGroup()
        ring = Circle(radius=RING_SIZE * self.scale / 2, color=RING_COLOUR, stroke_width=3)
        ring.move_to(self.icons[state.selected].get_center())
        lines = [self.line(line, state.layout) for line in self.plane.lines_through(state.selected)]
        return VGroup(*lines, ring)

    def line(self, line: Line, layout: GridLayout) -> VMobject:
        """A line as drawn in this layout, in its colour."""
        colour = self.line_colour(line)
        if is_arc_line(layout, line):
            return self._arc(colour, stroke_width=LINE_WIDTH)
        group = VGroup()
        for piece in line_path(layout, line):
            mob = Polyline(color=colour, stroke_width=LINE_WIDTH)
            mob.set_points_as_corners([self.to_scene(xy) for xy in piece.points])
            if piece.dashed:
                (ax, ay), (bx, by) = piece.points[0], piece.points[-1]
                dashes = max(2, round(DASHES_PER_SPACING * math.hypot(bx - ax, by - ay)))
                mob = DashedVMobject(mob, num_dashes=dashes)
            group.add(mob)
        return group

    def line_colour(self, line: Line) -> str:
        """The colour of the line's one key point; grey for the key line.

        Every line but one meets the key points' line in exactly one point.
        """
        keys = line & self.key_points
        return self.colours[next(iter(keys))] if len(keys) == 1 else KEY_LINE_COLOUR

    def to_scene(self, xy: tuple[float, float]) -> np.ndarray:
        """A position in grid spacings -> a point in the scene."""
        x, y = xy
        return np.array([(x - self.centre[0]) * self.scale, (y - self.centre[1]) * self.scale, 0.0])

    def from_scene(self, point) -> tuple[float, float]:
        """A point in the scene -> a position in grid spacings."""
        return (point[0] / self.scale + self.centre[0], point[1] / self.scale + self.centre[1])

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

    def _arc(self, colour: str, stroke_width: float) -> Arc:
        start, end = arc_span(self.order)
        return Arc(
            radius=arc_radius(self.order) * self.scale,
            start_angle=start,
            angle=end - start,
            arc_center=self.to_scene((0, 0)),
            color=colour,
            stroke_width=stroke_width,
        )

    def _icon(self, point: Point) -> Mobject:
        mob = Text(icon(point) + TEXT_STYLE, font=FONT, color=self.colour(point))
        mob.scale(ICON_SIZE * self.scale / max(mob.width, mob.height))
        return mob
