from dataclasses import dataclass
from itertools import product
from typing import NamedTuple

# a point is an icon
Point = int

# a line is a card
Line = set[Point]


Cell = tuple[int, int]  # (row, col) position in an AffineGrid


class AffineGrid(NamedTuple):
    """A projective plane drawn as a grid plus a line at infinity.

    Rows and columns are ordered so that every line of the plane is a
    straight line on the grid: starting from any cell, it advances by a fixed
    (row, col) step, wrapping around the edges (mod order). All lines with
    the same step are parallel and end at the same point at infinity.
    """

    # order x order points; grid[r][c] is the point where row r meets column c
    grid: list[list[Point]]

    # the order + 1 points of the removed line, in direction order: the
    # lines ending at at_infinity[k] advance by step(k) (see below)
    at_infinity: list[Point]

    @staticmethod
    def step(k: int) -> Cell:
        """The (row, col) step of the lines ending at at_infinity[k].

        Fixed for every grid: k = 0 is the columns (1, 0), k = 1 the rows
        (0, 1), and k >= 2 the lines of slope k - 1, stepping (1, k - 1).
        """
        if k == 0:
            return (1, 0)
        if k == 1:
            return (0, 1)
        return (1, k - 1)

    def lines_towards(self, direction: Point) -> list[list[Cell]]:
        """The `order` parallel lines ending at `direction`, as lists of cells."""
        n = len(self.grid)
        dr, dc = self.step(self.at_infinity.index(direction))
        # rows start in column 0; every other direction starts in row 0
        starts = [(r, 0) for r in range(n)] if dr == 0 else [(0, c) for c in range(n)]
        return [
            [((r + k * dr) % n, (c + k * dc) % n) for k in range(n)]
            for r, c in starts
        ]

    def to_projective_plane(self) -> "ProjectivePlane":
        """Rebuild the projective plane this grid was drawn from.

        Undoes ProjectivePlane.affine_grid. Each set of parallel grid lines
        gets back its shared point at infinity, and the points at infinity
        together form the line at infinity again.

        The plane has the same points and lines as the original. The order
        of `lines` can differ: the parallel lines come first, grouped by
        direction, and the line at infinity is last, so
        `plane.affine_grid(len(plane.lines) - 1)` draws the grid from the
        same line.
        """
        lines = [
            {self.grid[r][c] for r, c in cells} | {direction}
            for direction in self.at_infinity
            for cells in self.lines_towards(direction)
        ]
        lines.append(set(self.at_infinity))
        points = {p for row in self.grid for p in row} | set(self.at_infinity)
        # ProjectivePlane.__post_init__ checks the axioms, so a bad grid fails loudly
        return ProjectivePlane(order=len(self.grid), points=points, lines=tuple(lines))


def _canonical(vector: tuple[int, int, int], order: int) -> tuple[int, int, int]:
    """Return the standard representative of the projective point `vector`.

    In a projective plane, a vector and any non-zero multiple of it are the
    same point: mod 5, (1,2,3), (2,4,1), (3,1,4) and (4,3,2) are all one
    point. To give each point a single representation, scale the vector so
    its first non-zero coordinate is 1; e.g. (2,4,1) -> (1,2,3).

    `order` must be prime so that every non-zero value has an inverse mod
    `order` (pow raises ValueError otherwise, e.g. 2 mod 4).
    """
    # scan left to right for the first non-zero coordinate
    for v in vector:
        if v % order != 0:
            # inverse of v mod order: the number inv with v * inv == 1 (mod order)
            inv = pow(v, -1, order)
            # multiplying every coordinate by inv turns that coordinate into 1
            # and leaves the point unchanged (it is just another multiple)
            return tuple((c * inv) % order for c in vector)
    # (0, 0, 0) is not a point: it has no non-zero coordinate to normalise
    raise ValueError("zero vector has no canonical form")


@dataclass(frozen=True)
class ProjectivePlane:
    order: int

    points: set[Point]

    lines: tuple[Line, ...]

    def __post_init__(self):
        n = self.order
        expected = n * n + n + 1

        if len(self.points) != expected:
            raise ValueError(f"order {n} plane needs {expected} points, got {len(self.points)}")
        if len(self.lines) != expected:
            raise ValueError(f"order {n} plane needs {expected} lines, got {len(self.lines)}")
        for line in self.lines:
            if not line <= self.points:
                raise ValueError(f"line {line} contains points outside the plane")
            if len(line) != n + 1:
                raise ValueError(f"line {line} must have {n + 1} points, got {len(line)}")
        for i, a in enumerate(self.lines):
            for b in self.lines[i + 1:]:
                if len(a & b) != 1:
                    raise ValueError(f"lines {a} and {b} must share exactly one point")

    @classmethod
    def construct(cls, order: int) -> "ProjectivePlane":
        """Build the projective plane PG(2, order) over the integers mod `order`.

        `order` must be prime: arithmetic mod a non-prime is not a field, so
        some values have no inverse and `_canonical` raises (e.g. order 4).
        """
        # Points of PG(2, q) are the 1-dimensional subspaces of the 3D vector
        # space over GF(q): non-zero vectors (x, y, z), where vectors that are
        # scalar multiples of each other count as the same point. Reducing each
        # vector to its canonical representative (first non-zero coordinate
        # scaled to 1) and collecting them in a set removes those duplicates,
        # leaving exactly (q^3 - 1) / (q - 1) = q^2 + q + 1 points.
        # Sorting makes the numbering deterministic.
        vectors = sorted({
            _canonical(v, order)
            for v in product(range(order), repeat=3)
            if v != (0, 0, 0)
        })
        # number the points 0 .. q^2 + q; these integers are the symbols
        index = {v: i for i, v in enumerate(vectors)}

        # By duality, lines are also described by canonical vectors (a, b, c):
        # the line [a, b, c] is the set of points p with a*x + b*y + c*z = 0
        # (mod q). Reusing the same canonical vectors therefore gives exactly
        # one line per point, i.e. q^2 + q + 1 lines, each containing q + 1
        # points. Any two distinct lines meet in exactly one point (the
        # solution of two independent linear equations, up to scaling).
        lines = tuple(
            set(
                index[p] for p in vectors
                if (a * p[0] + b * p[1] + c * p[2]) % order == 0
            )
            for a, b, c in vectors
        )

        # __post_init__ re-checks every axiom, so a wrong construction fails loudly
        return cls(order=order, points=set(index.values()), lines=lines)

    def affine_grid(self, infinity: int | None = None) -> AffineGrid:
        """Draw the plane as an order x order grid plus the points at infinity.

        Removing any one line (the "line at infinity") and its order + 1
        points leaves order^2 points that form a grid. The rows and columns
        are ordered so that every line is straight on the grid (see
        AffineGrid), which turns the grid into real coordinates:
        grid[y][x] is the point (x, y) and each line is y = m*x + b (mod order).

        `infinity` is the index of the line to remove. Any line works and
        each choice gives a different grid. It defaults to line order + 1,
        which for planes made by `construct` is the line w = 0, so the grid
        comes out as grid[y][x] = order + 1 + order * x + y.

        Uses only which points lie on which lines, so it works for any valid
        plane of prime order, however it was built.
        """
        if infinity is None:
            infinity = self.order + 1
        n = self.order
        line_at_infinity = self.lines[infinity]
        at_infinity = sorted(line_at_infinity)

        # --- small geometry helpers, all based on "two lines share one point"
        def line_through(p: Point, q: Point) -> Line:
            # any two distinct points lie on exactly one line
            return next(line for line in self.lines if p in line and q in line)

        def meet(a: Line, b: Line) -> Point:
            # any two distinct lines share exactly one point
            (p,) = a & b
            return p

        def end(line: Line) -> Point:
            # where a grid line reaches the line at infinity: its direction
            return meet(line, line_at_infinity)

        def parallel(line: Line, p: Point) -> Line:
            # the line through p with the same direction as `line`
            return line_through(p, end(line))

        def translate(p: Point, origin: Point, target: Point) -> Point:
            # Move p by the translation that sends origin to target, using the
            # parallelogram rule: origin, target, result, p form a
            # parallelogram, so the result is where the line through p
            # parallel to (origin, target) meets the line through target
            # parallel to (origin, p).
            if p == origin:
                return target
            step = line_through(origin, target)
            if p not in step:
                return meet(parallel(step, p), parallel(line_through(origin, p), target))
            # p is on the line of travel, so the parallelogram is flat; go via
            # a helper point h off that line: p moves like h does, keeping the
            # segment (h, p) parallel to itself.
            h = min(q for q in self.points - line_at_infinity if q not in step)
            h_moved = translate(h, origin, target)
            return meet(step, parallel(line_through(h, p), h_moved))

        # --- choose a frame: an origin and the three directions of the axes
        horizontal, vertical, diagonal = at_infinity[1], at_infinity[0], at_infinity[2]
        origin = min(self.points - line_at_infinity)
        row_0 = line_through(origin, horizontal)
        col_0 = line_through(origin, vertical)
        # unit point (1, 1): a point on the diagonal through the origin
        unit = min(line_through(origin, diagonal) - {origin, diagonal})
        # (1, 0) and (0, 1): project the unit point onto both axes
        x_1 = meet(row_0, line_through(unit, vertical))
        y_1 = meet(col_0, line_through(unit, horizontal))

        # --- step along each axis from the origin, one unit at a time, so
        # column c is the one through (c, 0) and row r the one through (0, r)
        x_axis, y_axis = [origin], [origin]
        for _ in range(n - 1):
            x_axis.append(translate(x_axis[-1], origin, x_1))
            y_axis.append(translate(y_axis[-1], origin, y_1))
        cols = [line_through(p, vertical) for p in x_axis]
        rows = [line_through(p, horizontal) for p in y_axis]

        # a row and a column meet in exactly one point, which fills that cell
        grid = [[meet(row, col) for col in cols] for row in rows]

        # --- put the points at infinity in direction order (see
        # AffineGrid.step): columns, rows, then slope 1, 2, ... order - 1.
        # From the origin at (0, 0), each non-row line reaches row 1 in
        # column m, its slope (0 for columns); rows never reach row 1.
        cell = {p: (r, c) for r, line in enumerate(grid) for c, p in enumerate(line)}
        ordered = [horizontal] * (n + 1)
        for d in at_infinity:
            if d != horizontal:
                (p,) = (q for q in line_through(origin, d) if q != d and cell[q][0] == 1)
                m = cell[p][1]
                ordered[0 if m == 0 else m + 1] = d

        return AffineGrid(grid=grid, at_infinity=ordered)


PLANE_OF_ORDER_5 = ProjectivePlane.construct(5)
