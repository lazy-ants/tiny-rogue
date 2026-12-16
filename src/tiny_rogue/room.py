"""Rectangular rooms."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from .geometry import Point


@dataclass(frozen=True)
class Room:
    x: int
    y: int
    w: int
    h: int

    @property
    def center(self) -> Point:
        return (self.x + self.w // 2, self.y + self.h // 2)

    def points(self) -> Iterator[Point]:
        for yy in range(self.y, self.y + self.h):
            for xx in range(self.x, self.x + self.w):
                yield (xx, yy)

    def contains(self, p: Point) -> bool:
        return self.x <= p[0] < self.x + self.w and self.y <= p[1] < self.y + self.h

    def intersects(self, other: Room, margin: int = 1) -> bool:
        """True if the rooms overlap or are closer than ``margin`` tiles."""
        return not (
            self.x + self.w + margin <= other.x
            or other.x + other.w + margin <= self.x
            or self.y + self.h + margin <= other.y
            or other.y + other.h + margin <= self.y
        )
