"""What is shown: plain data, replaced (never mutated) on each event."""

from dataclasses import dataclass

from layout import GridLayout
from plane import Point


@dataclass(frozen=True)
class ViewState:
    layout: GridLayout  # where every point is
    selected: Point | None = None  # the clicked point
    toggled: frozenset[Point] = frozenset()  # key points whose lines are on

    @classmethod
    def initial(cls, layout: GridLayout) -> "ViewState":
        """The starting layout, nothing selected or toggled."""
        return cls(layout=layout)
