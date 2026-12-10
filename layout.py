"""How the plane is shown: an affine grid plus an arc of points at infinity.

The layout is a coordinate chart. Each slot has homogeneous coordinates:
grid slot (x, y) is (x : y : 1), the arc slot of slope m is (1 : m : 0) and
the vertical arc slot is (0 : 1 : 0). The plane's lines are derived from
these coordinates, so the layout builds the plane; the plane itself keeps
no coordinates.
"""

from dataclasses import dataclass
from itertools import product

from plane import Line, Point, ProjectivePlane

Coords = tuple[int, int, int]


@dataclass(frozen=True)
class GridSlot:
    x: int  # column, 0 = left
    y: int  # row, 0 = bottom


@dataclass(frozen=True)
class ArcSlot:
    slope: int | None  # 0 .. order-1, None = vertical


Slot = GridSlot | ArcSlot


@dataclass(frozen=True)
class Layout:
    order: int
    # slot id = index: the grid row by row from the bottom-left, then the arc
    # by slope 0 .. order-1, then vertical
    slots: tuple[Slot, ...]
    # key k + 1 (F4) belongs to key_points[k]: horizontal, slope 1 ..
    # order-1, vertical
    key_points: tuple[Point, ...]

    def coordinates(self, slot: Slot) -> Coords:
        match slot:
            case GridSlot(x, y):
                return (x, y, 1)
            case ArcSlot(None):
                return (0, 1, 0)
            case ArcSlot(m):
                return (1, m, 0)


def is_prime(n: int) -> bool:
    return n >= 2 and all(n % d for d in range(2, int(n**0.5) + 1))


def build(order: int) -> tuple[ProjectivePlane, Layout]:
    """The plane of the given prime order and its layout.

    Point ids start out equal to slot ids: point i is first shown in slot i.
    """
    if not is_prime(order):
        raise ValueError(f"order must be prime, got {order}")
    n = order
    slots: tuple[Slot, ...] = (
        *(GridSlot(x, y) for y in range(n) for x in range(n)),
        *(ArcSlot(m) for m in range(n)),
        ArcSlot(None),
    )
    layout = Layout(order=n, slots=slots, key_points=tuple(range(n * n, n * n + n + 1)))

    # a line is the set of points whose coordinates (x : y : z) satisfy
    # ax + by + cz = 0; (a, b, c) and its nonzero multiples give the same line
    coords = [layout.coordinates(s) for s in slots]
    lines: set[Line] = set()
    for a, b, c in product(range(n), repeat=3):
        if (a, b, c) != (0, 0, 0):
            lines.add(frozenset(
                p for p, (x, y, z) in enumerate(coords) if (a * x + b * y + c * z) % n == 0
            ))
    plane = ProjectivePlane(order=n, lines=tuple(sorted(lines, key=sorted)))
    return plane, layout
