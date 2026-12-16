"""Field of view by recursive shadowcasting (eight octants)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .geometry import Point, line

if TYPE_CHECKING:
    from .level import Level

# Transformation matrices that map an octant onto the first one.
_MULT = (
    (1, 0, 0, -1, -1, 0, 0, 1),
    (0, 1, -1, 0, 0, -1, 1, 0),
    (0, 1, 1, 0, 0, -1, -1, 0),
    (1, 0, 0, 1, -1, 0, 0, -1),
)


def compute_fov(level: Level, origin: Point, radius: int) -> set[Point]:
    """Every tile within ``radius`` that has a line of sight to ``origin``.

    Opaque tiles (walls) at the edge of the lit area are included so rooms get outlined.
    """
    visible: set[Point] = {origin}
    for octant in range(8):
        _cast(
            level,
            visible,
            origin,
            1,
            1.0,
            0.0,
            radius,
            (_MULT[0][octant], _MULT[1][octant], _MULT[2][octant], _MULT[3][octant]),
        )
    return visible


def _cast(
    level: Level,
    visible: set[Point],
    origin: Point,
    row: int,
    start: float,
    end: float,
    radius: int,
    mult: tuple[int, int, int, int],
) -> None:
    if start < end:
        return
    xx, xy, yx, yy = mult
    cx, cy = origin
    radius_sq = radius * radius
    new_start = start
    for j in range(row, radius + 1):
        dx, dy = -j - 1, -j
        blocked = False
        while dx <= 0:
            dx += 1
            x = cx + dx * xx + dy * xy
            y = cy + dx * yx + dy * yy
            left_slope = (dx - 0.5) / (dy + 0.5)
            right_slope = (dx + 0.5) / (dy - 0.5)
            if start < right_slope:
                continue
            if end > left_slope:
                break
            if dx * dx + dy * dy <= radius_sq:
                visible.add((x, y))
            opaque = not level.transparent((x, y))
            if blocked:
                if opaque:
                    new_start = right_slope
                    continue
                blocked = False
                start = new_start
            elif opaque and j < radius:
                blocked = True
                _cast(level, visible, origin, j + 1, start, left_slope, radius, mult)
                new_start = right_slope
        if blocked:
            break


def has_line_of_sight(level: Level, a: Point, b: Point) -> bool:
    """True if no opaque tile lies strictly between ``a`` and ``b`` on a straight line."""
    return all(level.transparent(p) for p in line(a, b)[1:-1])
