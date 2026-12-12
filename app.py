"""The projective plane explorer.

Run with: manim --renderer=opengl -p app.py PlaneExplorer
"""

import os

from manim import RendererType, Scene, VGroup, config

from controller import click, key_points, pick
from layout import build
from renderer import Renderer
from view_state import ViewState

# the plane's order; must be prime. PLANE_ORDER overrides it, e.g. to try n = 7
ORDER = int(os.environ.get("PLANE_ORDER", 5))


class PlaneExplorer(Scene):
    def construct(self):
        self.plane, layout = build(ORDER)
        self.key_points = key_points(layout)
        self.state = ViewState.initial(layout)
        # not self.renderer: Scene already uses that name for Manim's renderer
        self.view = Renderer(self.plane, layout, self.key_points)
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

    def on_mouse_press(self, point, button, modifiers):
        if button == "LEFT":
            picked = pick(self.state.layout, self.view.from_scene(point))
            self.show(click(self.state, picked))

    def on_mouse_drag(self, point, d_point, buttons, modifiers):
        """Do nothing: by default a drag rotates the camera, which would tilt
        the flat view and break clicking on points."""
