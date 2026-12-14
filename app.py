"""The projective plane explorer.

Run with: manim --renderer=opengl -p app.py PlaneExplorer
"""

import os

from manim import FadeIn, FadeOut, RendererType, Scene, VGroup, config
from manim.data_structures import MethodWithArgs
from pyglet.window import key

from controller import MOVES, RESET, click, help_line, key_point, key_points, move, pick
from layout import build
from view import View
from view_state import ViewState

# the plane's order; must be prime. PLANE_ORDER overrides it, e.g. to try n = 7
ORDER = int(os.environ.get("PLANE_ORDER", 5))
MOVE_TIME = 0.6  # seconds for the icons to reach their new places
FADE_TIME = 0.25  # seconds for the lines to come back after a move


class PlaneExplorer(Scene):
    def construct(self):
        self.plane, layout = build(ORDER)
        self.start = layout  # for reset
        self.key_points = key_points(layout)
        self.state = ViewState.initial(layout)
        self.view = View(self.plane, layout, self.key_points)
        self.add(self.view.mobject(), self.view.help(help_line(ORDER)))
        self.overlay = VGroup()  # what depends on the state: ring and lines

        # keep the window open for keyboard and mouse input
        if config.renderer == RendererType.OPENGL:
            self.interactive_embed()

    def show(self, state: ViewState) -> None:
        """Make the screen match a new view state, instantly."""
        self.add(self.redraw(state))
        self.bring_to_front(*self.view.icons.values())  # lines go behind icons

    def redraw(self, state: ViewState) -> VGroup:
        """Take the state on: drop the old overlay, and return the new one,
        not yet on screen."""
        self.remove(self.overlay)
        self.state = state
        self.overlay = self.view.selection(state)
        return self.overlay

    def transform(self, transformation) -> None:
        """Move every point as the transformation says."""
        self.go_to(move(self.state, transformation), transformation)

    def reset(self) -> None:
        """Back to the initial view: the starting layout, nothing selected."""
        self.go_to(ViewState.initial(self.start))

    def go_to(self, state: ViewState, transformation=None) -> None:
        """Change to a new view state, animated: the lines fade out while
        the icons glide to their new places (by the transformation, if
        any: see View.moves), then the new state's lines fade in."""
        slide = self.view.moves(self.state.layout, state.layout, transformation)
        moves = [] if slide is None else [slide]
        if self.overlay.submobjects:
            moves.append(FadeOut(self.overlay))
        if moves:
            self.play(*moves, run_time=MOVE_TIME)
        overlay = self.redraw(state)
        if overlay.submobjects:
            self.play(FadeIn(overlay), run_time=FADE_TIME)
        self.bring_to_front(*self.view.icons.values())

    def soon(self, method, *args) -> None:
        """Run method(*args) from the scene's main loop, after the current
        event. Key and mouse events arrive while the window is handing out
        its events; an animation played there hands out events itself, and
        when it ends the window holds back the rest until a later frame, so
        the next key seems to need pressing twice. Outside the live window,
        run it now."""
        if self.interactive_mode:
            self.queue.put(MethodWithArgs(method, args, {}))
        else:
            method(*args)

    def select(self, point, modifiers) -> None:
        """What a click on a point, or its number key, does. Holding Shift
        adds to the selection instead of replacing it."""
        self.show(click(self.state, point, add=bool(modifiers & key.MOD_SHIFT)))

    def select_at(self, scene_point, modifiers) -> None:
        """What a click does: select the point under it, in the layout as
        it is now."""
        self.select(pick(self.state.layout, self.view.from_scene(scene_point)), modifiers)

    def on_key_press(self, symbol, modifiers):
        """A number key selects its key point; r, s, t and p move the points
        (see MOVES); 0 resets; other keys keep Manim's meaning (q quits).
        Everything waits its turn (see soon): events keep arriving while a
        move plays, and a selection made then would be drawn for the old
        layout, and lost when the move ends."""
        char = chr(symbol) if symbol < 0x110000 else ""
        point = key_point(self.key_points, char)
        if char in MOVES:
            self.soon(self.transform, MOVES[char])
        elif char == RESET:
            self.soon(self.reset)
        elif point is not None:
            self.soon(self.select, point, modifiers)
        else:
            super().on_key_press(symbol, modifiers)

    def on_mouse_press(self, point, button, modifiers):
        if button == "LEFT":
            # picked once any move has finished, among the points as they then are
            self.soon(self.select_at, point.copy(), modifiers)

    def on_mouse_drag(self, point, d_point, buttons, modifiers):
        """Do nothing: by default a drag rotates the camera, which would tilt
        the flat view and break clicking on points."""

    def on_mouse_motion(self, point, d_point):
        """Only follow the mouse: by default, moving it with Shift held pans
        the camera, which would move the view while Shift adds to the
        selection, and break clicking on points."""
        self.mouse_point.move_to(point)

    def on_mouse_scroll(self, point, offset):
        """Do nothing: by default the wheel zooms the camera, which would
        make clicks pick the wrong points."""
