"""Builds the Manim objects for a view: icons, the arc, and the lines.

The icons are made once and moved, never rebuilt, so each keeps its
identity on screen; the scene animates them to their targets.
"""

import numpy as np
from manim import DOWN, GREY, WHITE, YELLOW, Animation, Arc, Circle, Dot, Mobject, Polygon, Text, VGroup, VMobject, config

from manim.mobject.opengl.opengl_compatibility import ConvertToOpenGL

from layout import GridLayout
from plane import Line, Point, ProjectivePlane
from style import STRAIGHT, arc_radius, arc_span, arrowhead, colours, icon, lead_in, line_path, position, travel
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
DOT_RADIUS = 0.025  # the dots leading a wrapped line back in, in grid spacings
RING_COLOUR = YELLOW  # around each selected point
RING_SIZE = 0.8  # the ring's diameter, in grid spacings
HELP_COLOUR = GREY
HELP_FONT_SIZE = 12
# the size the help line is laid out at, before scaling down to HELP_FONT_SIZE:
# laid out small, Pango rounds the letter spacing badly
HELP_LAYOUT_SIZE = 48
HELP_STRIP = 0.5  # the height kept free for the help line, at the bottom of the frame
HELP_EDGE = 0.15  # the help line's gap from the bottom of the frame


class PathMobject(VMobject, metaclass=ConvertToOpenGL):
    """A line through a list of points.

    A plain VMobject breaks the OpenGL renderer: Manim only swaps in its
    OpenGL counterpart for classes declared with this metaclass, as its
    own shapes are.
    """


class Slide(Animation):
    """Slides icons along their paths, each as one piece.

    Manim's own move animations copy every icon first, and morph its
    shape point by point; with dozens of icons that held up the start of
    each move. This one only moves the icons.
    """

    def __init__(self, icons: list[Mobject], paths: list, **kwargs):
        super().__init__(VGroup(*icons), **kwargs)
        self.moving = list(zip(icons, paths))

    def create_starting_mobject(self) -> Mobject:
        return VGroup()  # nothing to copy: the paths say where each icon starts

    def interpolate_mobject(self, alpha: float) -> None:
        for mob, path in self.moving:
            mob.move_to(path(alpha))


class View:
    def __init__(self, plane: ProjectivePlane, layout: GridLayout, key_points: tuple[Point, ...]):
        self.plane = plane
        self.order = layout.order
        self.key_points = frozenset(key_points)
        self._fit_to_frame(layout)
        self.colours = colours(key_points)
        self.icons: dict[Point, Mobject] = {}
        for point, target in self.targets(layout).items():
            self.icons[point] = self._icon(point).move_to(target)
        self.arc = self._arc(ARC_COLOUR, stroke_width=2)

    def targets(self, layout: GridLayout) -> dict[Point, np.ndarray]:
        """Where each point's icon belongs in this layout, in the scene."""
        return {layout.point_at(slot): self.to_scene(position(slot, self.order)) for slot in layout.slots()}

    def moves(self, old: GridLayout, new: GridLayout, transformation=None) -> "Slide | None":
        """The animation taking every icon that moves from its place in the
        old layout to its place in the new one, by the given transformation
        if any, along its travel path: along the arc (unless the
        transformation is one of style.STRAIGHT), round the grid, or
        straight (see style.travel). None if nothing moves."""
        along_arc = transformation not in STRAIGHT
        paths = {
            point: travel(old.slot_of(point), new.slot_of(point), self.order, along_arc)
            for point in self.icons
            if old.slot_of(point) != new.slot_of(point)
        }
        if not paths:
            return None
        return Slide([self.icons[p] for p in paths], [self._in_scene(path) for path in paths.values()])

    def _in_scene(self, path):
        """The path, in scene coordinates."""
        return lambda t: self.to_scene(path(t))

    def mobject(self) -> VGroup:
        """Everything to add to the scene; the arc is behind the icons."""
        return VGroup(self.arc, *self.icons.values())

    def selection(self, state: ViewState) -> VGroup:
        """The lines through the selected points, each drawn once, then a
        ring around each selected point; empty if none."""
        lines = {line for point in state.selected for line in self.plane.lines_through(point)}
        rings = []
        for point in sorted(state.selected):
            ring = Circle(radius=RING_SIZE * self.scale / 2, color=RING_COLOUR, stroke_width=3)
            rings.append(ring.move_to(self.icons[point].get_center()))
        return VGroup(*(self.line(line, state.layout) for line in sorted(lines, key=sorted)), *rings)

    def line(self, line: Line, layout: GridLayout) -> VMobject:
        """A line as drawn in this layout, in its colour."""
        colour = self.line_colour(line)
        pieces = line_path(layout, line)
        if not pieces:  # the line made of the arc's points
            return self._arc(colour, stroke_width=LINE_WIDTH)
        group = VGroup()
        for piece in pieces:
            mob = PathMobject(color=colour, stroke_width=LINE_WIDTH)
            mob.set_points_as_corners([self.to_scene(xy) for xy in piece.points])
            group.add(mob)
            if piece.arrow:
                head = [self.to_scene(xy) for xy in arrowhead(*piece.points[-2:])]
                group.add(Polygon(*head, color=colour, fill_opacity=1, stroke_width=1))
            if piece.dots:
                for xy in lead_in(*piece.points[:2]):
                    group.add(Dot(self.to_scene(xy), radius=DOT_RADIUS * self.scale, color=colour))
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
        return np.array([(x - self.centre[0]) * self.scale, (y - self.centre[1]) * self.scale + self.lift, 0.0])

    def from_scene(self, point) -> tuple[float, float]:
        """A point in the scene -> a position in grid spacings."""
        return (point[0] / self.scale + self.centre[0], (point[1] - self.lift) / self.scale + self.centre[1])

    def help(self, line: str) -> Mobject:
        """The help line, along the bottom of the frame."""
        text = Text(line, font=FONT, font_size=HELP_LAYOUT_SIZE, color=HELP_COLOUR)
        return text.scale(HELP_FONT_SIZE / HELP_LAYOUT_SIZE).to_edge(DOWN, buff=HELP_EDGE)

    def colour(self, point: Point) -> str:
        """A key point's own colour; white for the others."""
        return self.colours.get(point, WHITE)

    def _fit_to_frame(self, layout: GridLayout) -> None:
        """Scale and centre the grid and arc to fill the frame, above the
        strip kept for the help line.

        Depends only on the order, not on where the points are, so the
        picture never jumps when points move.
        """
        xs, ys = zip(*(position(slot, self.order) for slot in layout.slots()))
        pad = ICON_SIZE  # room for the icons on the edges
        width = max(xs) - min(xs) + pad
        height = max(ys) - min(ys) + pad
        self.scale = MARGIN * min(config.frame_width / width, (config.frame_height - HELP_STRIP) / height)
        self.centre = ((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2)
        self.lift = HELP_STRIP / 2  # how far the picture sits above the frame's centre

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
