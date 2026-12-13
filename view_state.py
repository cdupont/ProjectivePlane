"""What is shown: plain data, replaced (never mutated) on each event."""

from dataclasses import dataclass

from layout import GridLayout
from plane import Point


@dataclass(frozen=True)
class ViewState:
    layout: GridLayout  # where every point is
    selected: Point | None = None  # the point clicked, or chosen by its key

    @classmethod
    def initial(cls, layout: GridLayout) -> "ViewState":
        """The starting layout, nothing selected."""
        return cls(layout=layout)
