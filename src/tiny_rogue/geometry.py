"""Small grid geometry helpers. Points are ``(x, y)`` tuples, ``y`` grows downwards."""

from __future__ import annotations

Point = tuple[int, int]

DIRS_4: tuple[Point, ...] = ((0, -1), (1, 0), (0, 1), (-1, 0))
DIRS_8: tuple[Point, ...] = (
    (0, -1),
    (1, -1),
    (1, 0),
    (1, 1),
    (0, 1),
    (-1, 1),
    (-1, 0),
    (-1, -1),
)


def add(p: Point, d: Point) -> Point:
    return (p[0] + d[0], p[1] + d[1])


def chebyshev(a: Point, b: Point) -> int:
    """Distance when diagonal steps cost the same as orthogonal ones."""
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def manhattan(a: Point, b: Point) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def line(a: Point, b: Point) -> list[Point]:
    """Bresenham line from ``a`` to ``b`` inclusive of both end points."""
    x0, y0 = a
    x1, y1 = b
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    points = []
    while True:
        points.append((x0, y0))
        if (x0, y0) == (x1, y1):
            return points
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy
