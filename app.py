"""The projective plane explorer.

Run with: manim --renderer=opengl -p app.py PlaneExplorer
"""

import os

from manim import RendererType, Scene, VGroup, config
from pyglet.window import key

from controller import click, key_point, key_points, pick
from layout import build
from view import View
from view_state import ViewState

# the plane's order; must be prime. PLANE_ORDER overrides it, e.g. to try n = 7
ORDER = int(os.environ.get("PLANE_ORDER", 5))


class PlaneExplorer(Scene):
    def construct(self):
        self.plane, layout = build(ORDER)
        self.key_points = key_points(layout)
        self.state = ViewState.initial(layout)
        self.view = View(self.plane, layout, self.key_points)
        self.add(self.view.mobject())
        self.overlay = VGroup()  # what depends on the state: ring and lines

        # keep the window open for keyboard and mouse input
        if config.renderer == RendererType.OPENGL:
            self.interactive_embed()

    def show(self, state: ViewState) -> None:
        """Make the screen match a new view state (instantly, for now)."""
        self.state = state
        self.remove(self.overlay)
        self.overlay = self.view.selection(state)
        self.add(self.overlay)
        self.bring_to_front(*self.view.icons.values())  # lines go behind icons

    def select(self, point, modifiers) -> None:
        """What a click on a point, or its number key, does. Holding Shift
        adds to the selection instead of replacing it."""
        self.show(click(self.state, point, add=bool(modifiers & key.MOD_SHIFT)))

    def on_key_press(self, symbol, modifiers):
        """A number key selects its key point; other keys keep Manim's
        meaning (q quits)."""
        point = key_point(self.key_points, chr(symbol)) if symbol < 0x110000 else None
        if point is None:
            super().on_key_press(symbol, modifiers)
        else:
            self.select(point, modifiers)

    def on_mouse_press(self, point, button, modifiers):
        if button == "LEFT":
            self.select(pick(self.state.layout, self.view.from_scene(point)), modifiers)

    def on_mouse_drag(self, point, d_point, buttons, modifiers):
        """Do nothing: by default a drag rotates the camera, which would tilt
        the flat view and break clicking on points."""

    def on_mouse_motion(self, point, d_point):
        """Only follow the mouse: by default, moving it with Shift held pans
        the camera, which would move the view while Shift adds to the
        selection, and break clicking on points."""
        self.mouse_point.move_to(point)
