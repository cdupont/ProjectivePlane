"""What is shown: plain data, replaced (never mutated) on each event."""

from dataclasses import dataclass

from layout import Layout
from plane import Point


@dataclass(frozen=True)
class ViewState:
    placement: tuple[Point, ...]  # slot id -> the point shown there
    selected: Point | None = None  # F2
    toggled: frozenset[Point] = frozenset()  # key points whose lines are on (F4)

    @classmethod
    def initial(cls, layout: Layout) -> "ViewState":
        """Every point in its starting slot, nothing selected or toggled."""
        return cls(placement=tuple(range(len(layout.slots))))
