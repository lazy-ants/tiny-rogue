"""Dungeon generation: carve rooms and connect them with corridors."""

from __future__ import annotations

from .level import Level
from .room import Room
from .tiles import Tile


def carve_room(level: Level, room: Room) -> None:
    for p in room.points():
        level.set(p, Tile.FLOOR)
