"""Dungeon generation: carve rooms and connect them with corridors."""

from __future__ import annotations

import random

from .geometry import manhattan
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


MAP_WIDTH = 60
MAP_HEIGHT = 20


def generate_level(
    rng: random.Random,
    width: int = MAP_WIDTH,
    height: int = MAP_HEIGHT,
    max_rooms: int = 9,
    min_size: int = 4,
    max_size: int = 10,
) -> Level:
    """Scatter non-overlapping rooms and chain them with corridors.

    Rooms are connected in creation order, so every room is reachable from the first one.
    A few extra corridors between random rooms add loops so fights are not always in a line.
    """
    level = Level(width, height)
    for _ in range(max_rooms * 6):
        if len(level.rooms) >= max_rooms:
            break
        w = rng.randint(min_size, max_size)
        h = rng.randint(min_size - 1, max(min_size, max_size // 2))
        room = Room(rng.randint(1, width - w - 2), rng.randint(1, height - h - 2), w, h)
        if any(room.intersects(other, margin=2) for other in level.rooms):
            continue
        carve_room(level, room)
        if level.rooms:
            connect_rooms(level, level.rooms[-1], room, rng.random() < 0.5)
        level.rooms.append(room)

    for _ in range(len(level.rooms) // 3):
        a, b = rng.sample(level.rooms, 2) if len(level.rooms) >= 2 else (None, None)
        if a is not None and b is not None:
            connect_rooms(level, a, b, rng.random() < 0.5)
    place_stairs(level)
    return level


def place_stairs(level: Level) -> None:
    """Start in the first room and put the way down in the room farthest from it."""
    first = level.rooms[0]
    level.start = first.center
    farthest = max(level.rooms[1:], key=lambda r: manhattan(r.center, first.center), default=first)
    if farthest is first:  # degenerate single-room level
        farthest_point = max(level.floor_points(), key=lambda p: manhattan(p, level.start))
    else:
        farthest_point = farthest.center
    level.stairs_down = farthest_point
    level.set(farthest_point, Tile.STAIRS_DOWN)
