"""What is shown: plain data, replaced (never mutated) on each event."""

from dataclasses import dataclass

from layout import GridLayout
from plane import Point


@dataclass(frozen=True)
class ViewState:
    layout: GridLayout  # where every point is
    selected: frozenset[Point] = frozenset()  # points clicked, or chosen by their keys

    @classmethod
    def initial(cls, layout: GridLayout) -> "ViewState":
        """The starting layout, nothing selected."""
        return cls(layout=layout)
