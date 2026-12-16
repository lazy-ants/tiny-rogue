"""Pure rendering: turn game state into draw commands. No curses in here.

Layout for the minimum 80x24 terminal::

    rows 0-19   map (60 columns)  | sidebar (columns 61-79)
    rows 20-22  message log
    row  23     key hints
"""

from __future__ import annotations

from dataclasses import dataclass

from . import items
from .game import Game
from .geometry import Point
from .tiles import Tile, glyph

MIN_COLS = 80
MIN_ROWS = 24
MAP_ROWS = 20
MAP_COLS = 60


@dataclass(frozen=True)
class Draw:
    """Write ``text`` at row ``y``, column ``x`` using a named style."""

    y: int
    x: int
    text: str
    style: str = "plain"


def tile_cell(game: Game, pos: Point) -> tuple[str, str] | None:
    """Glyph and style for one map tile, or ``None`` if the player knows nothing about it."""
    level = game.level
    if not level.is_explored(pos):
        return None
    if not level.is_visible(pos):
        tile = level.get(pos)
        if tile == Tile.WALL:
            return glyph(tile), "wall_dim"
        if tile == Tile.STAIRS_DOWN:
            return glyph(tile), "stairs_dim"
        return glyph(tile), "floor_dim"

    if pos == game.player.pos:
        return game.player.glyph, "player"
    monster = game.monster_at(pos)
    if monster is not None:
        return monster.glyph, "boss" if monster.behaviour == "boss" else "monster"
    key = game.items.get(pos)
    if key is not None:
        return items.get(key).glyph, "gold" if key == "gold" else "item"
    if game.traps.get(pos):
        return "^", "trap"
    tile = level.get(pos)
    if tile == Tile.WALL:
        return glyph(tile), "wall"
    return glyph(tile), "stairs" if tile == Tile.STAIRS_DOWN else "floor"


def map_rows(game: Game) -> list[list[tuple[str, str]]]:
    """Every map row as ``(glyph, style)`` cells; unknown tiles are blank."""
    level = game.level
    return [
        [tile_cell(game, (x, y)) or (" ", "plain") for x in range(level.width)]
        for y in range(level.height)
    ]


def _runs(cells: list[tuple[str, str]]) -> list[tuple[int, str, str]]:
    """Collapse neighbouring cells with the same style into ``(start, text, style)`` runs."""
    runs: list[tuple[int, str, str]] = []
    for x, (ch, style) in enumerate(cells):
        if runs and runs[-1][2] == style and runs[-1][0] + len(runs[-1][1]) == x:
            start, text, _ = runs[-1]
            runs[-1] = (start, text + ch, style)
        else:
            runs.append((x, ch, style))
    return runs


def map_draws(game: Game) -> list[Draw]:
    draws = []
    for y, row in enumerate(map_rows(game)):
        for x, text, style in _runs(row):
            if text.strip() or style != "plain":
                draws.append(Draw(y, x, text, style))
    return draws


def build_frame(game: Game, cols: int = MIN_COLS, rows: int = MIN_ROWS) -> list[Draw]:
    return map_draws(game)
