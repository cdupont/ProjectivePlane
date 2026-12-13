"""How the plane is shown: an affine grid plus an arc of points at infinity.

The layout is a coordinate chart. Each slot has homogeneous coordinates:
grid slot (x, y) is (x : y : 1), the arc slot of slope m is (1 : m : 0) and
the vertical arc slot is (0 : 1 : 0). The plane's lines are derived from
these coordinates, so the layout builds the plane; the plane itself keeps
no coordinates.
"""

from dataclasses import dataclass, field
from collections.abc import Callable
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
class GridLayout:
    order: int
    # grid[x][y] is the point at column x, row y; (0, 0) is the bottom-left
    grid: tuple[tuple[Point, ...], ...]
    # arc[m] is the point at slope m; arc[order] is the vertical one
    arc: tuple[Point, ...]
    # the reverse lookup, point -> slot, filled in by __post_init__
    _slot_of: dict[Point, Slot] = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        n = self.order
        if len(self.grid) != n or any(len(column) != n for column in self.grid):
            raise ValueError(f"the grid must be {n} x {n}")
        if len(self.arc) != n + 1:
            raise ValueError(f"the arc must hold {n + 1} points")
        slot_of = {self.point_at(slot): slot for slot in self.slots()}
        if sorted(slot_of) != list(range(n * n + n + 1)):
            raise ValueError("every point must appear exactly once")
        object.__setattr__(self, "_slot_of", slot_of)

    def slots(self) -> tuple[Slot, ...]:
        """Every position: the grid column by column, then the arc."""
        n = self.order
        return (
            *(GridSlot(x, y) for x in range(n) for y in range(n)),
            *(ArcSlot(m) for m in range(n)),
            ArcSlot(None),
        )

    def point_at(self, slot: Slot) -> Point:
        match slot:
            case GridSlot(x, y):
                return self.grid[x][y]
            case ArcSlot(None):
                return self.arc[self.order]
            case ArcSlot(m):
                return self.arc[m]

    def slot_of(self, point: Point) -> Slot:
        return self._slot_of[point]

    @staticmethod
    def coordinates(slot: Slot) -> Coords:
        return coordinates(slot)

    def slot_at(self, coords: Coords) -> Slot:
        """The slot with these homogeneous coordinates, in any scaling."""
        return slot_at(coords, self.order)

    # Transformations act on positions, not on points: every point moves
    # from its slot to the transformed slot. Each returns a new layout and
    # leaves this one unchanged, so old and new can be animated. Which key
    # triggers which is the controller's business.

    def roll(self) -> "GridLayout":
        """Roll: (x, y) -> (x, y+1) mod n; arc slots stay fixed."""
        return self._moved(roll_slot)

    def shear(self) -> "GridLayout":
        """Shear: (x, y) -> (x, y+x) mod n; slope m -> m+1 mod n, vertical fixed."""
        return self._moved(shear_slot)

    def transpose(self) -> "GridLayout":
        """Transpose: (x, y) -> (y, x); slope m -> 1/m, horizontal <-> vertical."""
        return self._moved(transpose_slot)

    def projective_swap(self) -> "GridLayout":
        """Projective swap: (x : y : z) -> (z : y : x); the left column <-> the arc, vertical fixed."""
        return self._moved(projective_swap_slot)

    def _moved(self, move: Callable[[Slot, int], Slot]) -> "GridLayout":
        """The layout once the point in every slot s has moved to move(s, n).

        If move is not a bijection, some slot is left empty (-1) and the
        new layout is rejected by __post_init__.
        """
        n = self.order
        moved = {move(slot, n): self.point_at(slot) for slot in self.slots()}
        return GridLayout(
            order=n,
            grid=tuple(tuple(moved.get(GridSlot(x, y), -1) for y in range(n)) for x in range(n)),
            arc=(*(moved.get(ArcSlot(m), -1) for m in range(n)), moved.get(ArcSlot(None), -1)),
        )


# The transformations on a single slot. Plain functions of the slot and the
# order, so each can be checked without building a layout.


def roll_slot(slot: Slot, n: int) -> Slot:
    match slot:
        case GridSlot(x, y):
            return GridSlot(x, (y + 1) % n)
        case _:
            return slot


def shear_slot(slot: Slot, n: int) -> Slot:
    match slot:
        case GridSlot(x, y):
            return GridSlot(x, (y + x) % n)
        case ArcSlot(None):
            return slot
        case ArcSlot(m):
            return ArcSlot((m + 1) % n)


def transpose_slot(slot: Slot, n: int) -> Slot:
    match slot:
        case GridSlot(x, y):
            return GridSlot(y, x)
        case ArcSlot(None):
            return ArcSlot(0)
        case ArcSlot(0):
            return ArcSlot(None)
        case ArcSlot(m):
            return ArcSlot(pow(m, -1, n))


def projective_swap_slot(slot: Slot, n: int) -> Slot:
    x, y, z = coordinates(slot)
    return slot_at((z, y, x), n)


def coordinates(slot: Slot) -> Coords:
    """The slot's homogeneous coordinates (x : y : z)."""
    match slot:
        case GridSlot(x, y):
            return (x, y, 1)
        case ArcSlot(None):
            return (0, 1, 0)
        case ArcSlot(m):
            return (1, m, 0)


def slot_at(coords: Coords, n: int) -> Slot:
    """The slot with these homogeneous coordinates, in any scaling."""
    x, y, z = (c % n for c in coords)
    if z:
        inv = pow(z, -1, n)
        return GridSlot(x * inv % n, y * inv % n)
    if x:
        return ArcSlot(y * pow(x, -1, n) % n)
    if y:
        return ArcSlot(None)
    raise ValueError("(0 : 0 : 0) is not a point")


def is_prime(n: int) -> bool:
    return n >= 2 and all(n % d for d in range(2, int(n**0.5) + 1))


def build(order: int) -> tuple[ProjectivePlane, GridLayout]:
    """The plane of the given prime order and its starting layout.

    Points are numbered row by row from the bottom-left, (x, y) -> y*n + x,
    then along the arc: slope m -> n² + m, vertical -> n² + n.
    """
    if not is_prime(order):
        raise ValueError(f"order must be prime, got {order}")
    n = order
    layout = GridLayout(
        order=n,
        grid=tuple(tuple(y * n + x for y in range(n)) for x in range(n)),
        arc=tuple(range(n * n, n * n + n + 1)),
    )

    # a line is the set of points whose coordinates (x : y : z) satisfy
    # ax + by + cz = 0; (a, b, c) and its nonzero multiples give the same line
    placed = [(layout.point_at(s), coordinates(s)) for s in layout.slots()]
    lines: set[Line] = set()
    for a, b, c in product(range(n), repeat=3):
        if (a, b, c) != (0, 0, 0):
            lines.add(frozenset(
                p for p, (x, y, z) in placed if (a * x + b * y + c * z) % n == 0
            ))
    plane = ProjectivePlane(order=n, lines=tuple(sorted(lines, key=sorted)))
    return plane, layout
