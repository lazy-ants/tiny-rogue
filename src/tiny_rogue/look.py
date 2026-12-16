"""The look command: describe everything the player can currently see."""

from __future__ import annotations

from . import items
from .game import Game
from .geometry import Point, chebyshev
from .tiles import Tile

_COMPASS = {
    (0, -1): "north",
    (1, -1): "north-east",
    (1, 0): "east",
    (1, 1): "south-east",
    (0, 1): "south",
    (-1, 1): "south-west",
    (-1, 0): "west",
    (-1, -1): "north-west",
}


def _sign(n: int) -> int:
    return (n > 0) - (n < 0)


def direction(origin: Point, target: Point) -> str:
    """Rough compass bearing; ``here`` when standing on the target."""
    dx, dy = target[0] - origin[0], target[1] - origin[1]
    if dx == 0 and dy == 0:
        return "here"
    # Collapse near-axis bearings: (10, 1) is "east", not "south-east".
    if abs(dx) >= 2 * abs(dy):
        dy = 0
    elif abs(dy) >= 2 * abs(dx):
        dx = 0
    return _COMPASS[(_sign(dx), _sign(dy))]


def _where(game: Game, pos: Point) -> str:
    dist = chebyshev(game.player.pos, pos)
    bearing = direction(game.player.pos, pos)
    return "here" if dist == 0 else f"{dist} {'step' if dist == 1 else 'steps'} {bearing}"


def look_around(game: Game) -> list[str]:
    """Visible monsters, items, revealed traps and stairs, nearest first."""
    level = game.level
    found: list[tuple[int, str]] = []

    def add(pos: Point, text: str) -> None:
        found.append((chebyshev(game.player.pos, pos), f"{text}, {_where(game, pos)}"))

    for m in game.monsters:
        if level.is_visible(m.pos):
            mood = "fleeing" if m.fleeing else "hunting you" if m.alerted else "unaware"
            add(m.pos, f"{m.glyph} {m.name} ({m.hp}/{m.max_hp} HP, {mood})")
    for pos, key in game.items.items():
        if level.is_visible(pos):
            add(pos, f"{items.get(key).glyph} {items.get(key).name}")
    for pos, revealed in game.traps.items():
        if revealed and level.is_visible(pos):
            add(pos, f"^ spike trap ({game.trap_damage()} damage)")
    stairs = level.stairs_down
    if stairs is not None and level.is_visible(stairs) and level.get(stairs) == Tile.STAIRS_DOWN:
        add(stairs, "> stairs down")
    found.sort(key=lambda row: row[0])
    return [text for _, text in found]
