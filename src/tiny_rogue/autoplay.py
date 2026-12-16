"""Path planning shared by the player's auto-explore/travel commands and the bot."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from .geometry import DIRS_8, Point
from .pathing import find_path, nearest

if TYPE_CHECKING:
    from .game import Game

Planner = Callable[["Game"], "list[Point] | None"]


def is_frontier(game: Game, q: Point) -> bool:
    """An explored, walkable tile that touches somewhere not yet seen."""
    level = game.level
    if not level.is_explored(q) or not level.walkable(q):
        return False
    return any(
        level.in_bounds((q[0] + dx, q[1] + dy)) and not level.is_explored((q[0] + dx, q[1] + dy))
        for dx, dy in DIRS_8
    )


def _known_traps(game: Game) -> set[Point]:
    return {pos for pos, revealed in game.traps.items() if revealed}


def path_to_nearest(game: Game, wanted: Callable[[Point], bool]) -> list[Point] | None:
    """Shortest path over explored ground, steering around known traps when possible."""
    explored = game.level.explored
    goal = lambda q: q in explored and wanted(q)  # noqa: E731
    occupied = game.occupied()
    return nearest(game.level, game.player.pos, goal, blocked=_known_traps(game) | occupied) or (
        nearest(game.level, game.player.pos, goal, blocked=occupied)
    )


def path_to(game: Game, target: Point) -> list[Point] | None:
    traps = _known_traps(game)
    return find_path(game.level, game.player.pos, target, traps) or find_path(
        game.level, game.player.pos, target
    )


def loot_path(game: Game) -> list[Point] | None:
    spots = {
        pos
        for pos in game.items
        if game.level.is_explored(pos) and pos not in game.declined and pos != game.player.pos
    }
    return path_to_nearest(game, lambda q: q in spots) if spots else None


def frontier_path(game: Game) -> list[Point] | None:
    return path_to_nearest(game, lambda q: is_frontier(game, q))


def explore_path(game: Game) -> list[Point] | None:
    """Loot first, then the nearest unexplored edge."""
    return loot_path(game) or frontier_path(game)


def stairs_path(game: Game) -> list[Point] | None:
    stairs = game.level.stairs_down
    if stairs is None or not game.level.is_explored(stairs):
        return None
    return path_to(game, stairs)


def step_along(game: Game, path: list[Point]) -> bool:
    nxt, pos = path[0], game.player.pos
    return game.move_player(nxt[0] - pos[0], nxt[1] - pos[1])


def run(game: Game, planner: Planner, limit: int = 300) -> int:
    """Follow ``planner``'s path one step at a time until something interesting happens.

    Stops when a monster comes into view, HP drops, a message is logged (pickup, trap,
    hunger...), the plan runs out or ``limit`` turns have passed. Returns the turns spent.
    """
    spent = 0
    while spent < limit and not game.over:
        if game.enemies_in_sight():
            if spent == 0:
                game.log("You can't do that with enemies in sight.")
            else:
                game.log("You stop: something is in view!")
            break
        path = planner(game)
        if not path:
            break
        hp, logged = game.player.hp, len(game.messages)
        if not step_along(game, path):
            break
        spent += 1
        if game.player.hp < hp or len(game.messages) > logged:
            break
    return spent
