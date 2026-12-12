"""The projective plane as a pure incidence structure.

Points are ids (each shown as an icon), lines are sets of points. No
coordinates, no grid, no screen: those belong to the layout, which builds
the plane (see layout.py).
"""

from dataclasses import dataclass

Point = int
Line = frozenset[Point]


@dataclass(frozen=True)
class ProjectivePlane:
    order: int
    lines: tuple[Line, ...]

    @property
    def points(self) -> range:
        """Point ids 0 .. order² + order."""
        return range(self.order**2 + self.order + 1)

    def lines_through(self, point: Point) -> tuple[Line, ...]:
        """The order + 1 lines that contain the point."""
        return tuple(line for line in self.lines if point in line)
