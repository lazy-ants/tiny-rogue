"""Shared builders for tests: a flat arena that makes combat and AI easy to reason about."""

from __future__ import annotations

from tiny_rogue.dungeon import carve_room
from tiny_rogue.game import Game
from tiny_rogue.level import Level
from tiny_rogue.room import Room
from tiny_rogue.tiles import Tile


def arena_game(seed: int = 1, width: int = 40, height: int = 15) -> Game:
    """A game on an empty open floor: player at (5, 7), stairs at (width - 4, 7), no monsters."""
    g = Game(seed)
    level = Level(width, height)
    room = Room(1, 1, width - 2, height - 2)
    carve_room(level, room)
    level.rooms = [room]
    level.start = (5, 7)
    level.stairs_down = (width - 4, 7)
    level.set(level.stairs_down, Tile.STAIRS_DOWN)
    g.level = level
    g.monsters.clear()
    g.items.clear()
    g.player.pos = level.start
    g._refresh_view()
    return g
