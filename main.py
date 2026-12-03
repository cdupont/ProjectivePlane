from dataclasses import dataclass
from manim import *
import math
import random

PICTOGRAMS = ["★", "♥", "♦", "♣", "♠", "☀", "☂", "☁", "✈",
              "☺", "☎", "✉", "☯", "♫", "❄", "⌘"]

ICONS_PER_CARD = 6


@dataclass
class Card:
    icons: list[str]

    # initialize a Card given a list of icons.
    def mobject(self) -> VGroup:
        circle = Circle(radius=0.4, stroke_width=1).set_fill(PINK, opacity=1)

        icon_mobs = [Text(icon, color=WHITE) for icon in self.icons]
        # near-square layout regardless of icon count (1 icon -> 1 col, 6 icons -> 3 cols, ...)
        # built from plain .arrange() calls: arrange_in_grid's OpenGL implementation
        # has a runtime NameError bug (references Vector3D without importing it)
        cols = math.ceil(math.sqrt(len(self.icons)))
        icon_rows = [
            VGroup(*icon_mobs[i:i + cols]).arrange(RIGHT, buff=0.05)
            for i in range(0, len(icon_mobs), cols)
        ]
        icon_group = VGroup(*icon_rows).arrange(DOWN, buff=0.05)
        # scale uniformly by the tighter of the two dimensions so icons stay inside the circle
        scale = min(
            (circle.width * 0.8) / icon_group.width,
            (circle.height * 0.8) / icon_group.height,
        )
        icon_group.scale(scale)
        icon_group.move_to(circle.get_center())

        return VGroup(circle, icon_group)


class DefaultTemplate(ThreeDScene):
    def construct(self):
        # fixed for the whole scene; camera never moves
        self.set_camera_orientation(phi=70 * DEGREES, theta=20 * DEGREES)
        self.add(ThreeDAxes())

        rows = [
            [
                Card([random.choice(PICTOGRAMS) for _ in range(ICONS_PER_CARD)])
                for _ in range(5)
            ]
            for _ in range(5)
        ]

        n_rows = len(rows)
        n_cols = len(rows[0])
        spacing = 1.1
        # total arc length of one row once wrapped into a full circle
        circumference = n_cols * spacing

        card_mobs = [[card.mobject() for card in row] for row in rows]

        # lay the cards out flat first, in the XY-plane
        flat_grid = VGroup()
        for r, row_mobs in enumerate(card_mobs):
            h = (n_rows - 1) / 2 * spacing - r * spacing
            for c, mob in enumerate(row_mobs):
                s = (c - (n_cols - 1) / 2) * spacing
                mob.move_to(s * RIGHT + h * UP)
                flat_grid.add(mob)

        self.play(Create(flat_grid))
        self.wait()

        # Roll the flat sheet into a cylinder as one continuous bend, instead of
        # snapping to independently-computed start/end poses. At progress alpha,
        # curvature k = alpha * TAU / circumference; a card at flat offset s sits
        # at arc angle phi = s * k. This keeps the arc-length between any two
        # cards exactly equal to their flat spacing throughout the whole roll
        # (not just at the endpoints), so the flat and cylinder layouts always
        # line up, and the row axis (h, mapped to Y) never has to move.
        roll_animations = []
        for r, row_mobs in enumerate(card_mobs):
            h = (n_rows - 1) / 2 * spacing - r * spacing
            for c, mob in enumerate(row_mobs):
                s = (c - (n_cols - 1) / 2) * spacing
                state = {"phi": 0.0}

                def roll(m, alpha, s=s, h=h, state=state):
                    k = max(alpha, 1e-3) * TAU / circumference
                    phi = s * k
                    # card's own face normal tracks the arc's tangent, so it
                    # continuously tilts from facing flat (+Z) to facing radially
                    m.rotate(phi - state["phi"], axis=UP)
                    state["phi"] = phi
                    m.move_to(np.array([math.sin(phi) / k, h, -(1 - math.cos(phi)) / k]))

                roll_animations.append(UpdateFromAlphaFunc(mob, roll))

        self.play(*roll_animations, run_time=4)

        # spin the cylinder itself about its own (horizontal, Y) axis; camera stays put
        # self.play(Rotate(flat_grid, angle=TAU, axis=UP, run_time=6, rate_func=linear))

        # pause here for a live, mouse-orbitable view when run with --renderer=opengl
        if config.renderer == RendererType.OPENGL:
            self.interactive_embed()
