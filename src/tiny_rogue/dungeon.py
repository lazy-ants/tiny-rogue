"""Dungeon generation: carve rooms and connect them with corridors."""

from __future__ import annotations

from .level import Level
from .room import Room
from .tiles import Tile


def carve_room(level: Level, room: Room) -> None:
    for p in room.points():
        level.set(p, Tile.FLOOR)


def carve_h_tunnel(level: Level, x1: int, x2: int, y: int) -> None:
    for x in range(min(x1, x2), max(x1, x2) + 1):
        level.set((x, y), Tile.FLOOR)


def carve_v_tunnel(level: Level, y1: int, y2: int, x: int) -> None:
    for y in range(min(y1, y2), max(y1, y2) + 1):
        level.set((x, y), Tile.FLOOR)


def connect_rooms(level: Level, a: Room, b: Room, horizontal_first: bool) -> None:
    """Dig an L-shaped corridor between the centres of two rooms."""
    (ax, ay), (bx, by) = a.center, b.center
    if horizontal_first:
        carve_h_tunnel(level, ax, bx, ay)
        carve_v_tunnel(level, ay, by, bx)
    else:
        carve_v_tunnel(level, ay, by, ax)
        carve_h_tunnel(level, ax, bx, by)
