"""Tile kinds and their static properties."""

from __future__ import annotations

from enum import IntEnum


class Tile(IntEnum):
    WALL = 0
    FLOOR = 1
    STAIRS_DOWN = 2


_GLYPHS = {Tile.WALL: "#", Tile.FLOOR: ".", Tile.STAIRS_DOWN: ">"}
_WALKABLE = {Tile.WALL: False, Tile.FLOOR: True, Tile.STAIRS_DOWN: True}
_TRANSPARENT = {Tile.WALL: False, Tile.FLOOR: True, Tile.STAIRS_DOWN: True}


def glyph(tile: Tile) -> str:
    return _GLYPHS[tile]


def is_walkable(tile: Tile) -> bool:
    return _WALKABLE[tile]


def is_transparent(tile: Tile) -> bool:
    return _TRANSPARENT[tile]
