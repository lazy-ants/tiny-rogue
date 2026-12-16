"""The dungeon grid for a single floor."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .fov import compute_fov
from .geometry import DIRS_4, DIRS_8, Point, add
from .tiles import Tile, is_transparent, is_walkable

if TYPE_CHECKING:
    from .room import Room


class Level:
    def __init__(self, width: int, height: int) -> None:
        if width < 3 or height < 3:
            raise ValueError("level must be at least 3x3")
        self.width = width
        self.height = height
        self._tiles: list[list[Tile]] = [[Tile.WALL] * width for _ in range(height)]
        self.rooms: list[Room] = []
        self.start: Point = (1, 1)
        self.stairs_down: Point | None = None
        self.visible: set[Point] = set()
        self.explored: set[Point] = set()

    def in_bounds(self, p: Point) -> bool:
        return 0 <= p[0] < self.width and 0 <= p[1] < self.height

    def get(self, p: Point) -> Tile:
        """Tile at ``p``; anything outside the grid counts as wall."""
        if not self.in_bounds(p):
            return Tile.WALL
        return self._tiles[p[1]][p[0]]

    def set(self, p: Point, tile: Tile) -> None:
        if not self.in_bounds(p):
            raise IndexError(f"{p} is outside the {self.width}x{self.height} level")
        self._tiles[p[1]][p[0]] = tile

    def walkable(self, p: Point) -> bool:
        return is_walkable(self.get(p))

    def transparent(self, p: Point) -> bool:
        return is_transparent(self.get(p))

    def neighbours4(self, p: Point) -> list[Point]:
        return [q for q in (add(p, d) for d in DIRS_4) if self.walkable(q)]

    def neighbours8(self, p: Point) -> list[Point]:
        return [q for q in (add(p, d) for d in DIRS_8) if self.can_step(p, q)]

    def can_step(self, a: Point, b: Point) -> bool:
        """One step from ``a`` to adjacent ``b``; diagonals may not squeeze between two walls."""
        if not self.walkable(b):
            return False
        dx, dy = b[0] - a[0], b[1] - a[1]
        if dx and dy:
            return self.walkable((a[0] + dx, a[1])) or self.walkable((a[0], a[1] + dy))
        return True

    def floor_points(self) -> list[Point]:
        return [
            (x, y) for y in range(self.height) for x in range(self.width) if self.walkable((x, y))
        ]

    def update_fov(self, origin: Point, radius: int) -> None:
        """Recompute what is in sight and remember it for the map."""
        self.visible = compute_fov(self, origin, radius)
        self.explored |= self.visible

    def is_visible(self, p: Point) -> bool:
        return p in self.visible

    def is_explored(self, p: Point) -> bool:
        return p in self.explored

    def reveal_all(self) -> None:
        """Mark every walkable tile and its surrounding walls as explored (magic mapping)."""
        for p in self.floor_points():
            self.explored.add(p)
            for d in DIRS_8:
                self.explored.add(add(p, d))
        self.explored = {p for p in self.explored if self.in_bounds(p)}
