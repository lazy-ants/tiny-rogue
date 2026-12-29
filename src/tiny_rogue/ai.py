"""Monster behaviours. Each behaviour decides one action for one monster per turn."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from .entities import Monster
from .fov import has_line_of_sight
from .geometry import chebyshev

if TYPE_CHECKING:
    from .game import Game


def act(game: Game, monster: Monster) -> None:
    """Run one monster's turn."""
    if not monster.alerted:
        if not game.level.is_visible(monster.pos):
            return
        monster.alerted = True
    if game.turn % monster.speed != 0:
        return
    BEHAVIOURS.get(monster.behaviour, chase)(game, monster)


def adjacent_to_player(game: Game, monster: Monster) -> bool:
    return chebyshev(monster.pos, game.player.pos) == 1 and game.level.can_step(
        monster.pos, game.player.pos
    )


def step_toward_player(game: Game, monster: Monster) -> bool:
    """Move one tile downhill on the distance map towards the player."""
    dmap = game.distance_to_player()
    here = dmap.get(monster.pos)
    if here is None:
        return False
    occupied = game.occupied()
    best, best_dist = None, here
    for nxt in game.level.neighbours8(monster.pos):
        d = dmap.get(nxt)
        if d is None or nxt in occupied or nxt == game.player.pos:
            continue
        if d < best_dist:
            best, best_dist = nxt, d
    if best is None:
        return False
    monster.pos = best
    return True


def chase(game: Game, monster: Monster) -> None:
    if adjacent_to_player(game, monster):
        game.monster_attacks(monster)
    else:
        step_toward_player(game, monster)


def random_step(game: Game, monster: Monster) -> bool:
    """Flutter to a random free neighbouring tile."""
    occupied = game.occupied() | {game.player.pos}
    options = [n for n in game.level.neighbours8(monster.pos) if n not in occupied]
    if not options:
        return False
    monster.pos = game.rng.choice(options)
    return True


def erratic(game: Game, monster: Monster) -> None:
    """Bats: half of their moves are random, the rest are a normal chase."""
    if game.rng.random() < ERRATIC_CHANCE:
        random_step(game, monster)
    else:
        chase(game, monster)


ERRATIC_CHANCE = 0.5


def can_target(game: Game, monster: Monster) -> bool:
    """In range with a clear line, and in the player's view: nobody shoots unseen.

    The view is round and a range is square, so the far diagonals are in range but out of sight.
    """
    return (
        chebyshev(monster.pos, game.player.pos) <= monster.attack_range
        and game.level.is_visible(monster.pos)
        and has_line_of_sight(game.level, monster.pos, game.player.pos)
    )


def ranged(game: Game, monster: Monster) -> None:
    """Archers shoot from a distance when they can see the player and melee when cornered."""
    if adjacent_to_player(game, monster):
        game.monster_attacks(monster)
        return
    if can_target(game, monster):
        game.monster_attacks(monster, verb="shoots")
    else:
        step_toward_player(game, monster)


FLEE_BELOW = 0.4  # start fleeing under this fraction of max HP
RETURN_ABOVE = 0.7  # come back once healed past this fraction


def step_away_from_player(game: Game, monster: Monster) -> bool:
    """Move to the neighbouring tile that is farthest from the player (must gain distance)."""
    dmap = game.distance_to_player()
    far = 99
    here = dmap.get(monster.pos, far)
    occupied = game.occupied() | {game.player.pos}
    best, best_dist = None, here
    for nxt in game.level.neighbours8(monster.pos):
        d = dmap.get(nxt, far)
        if nxt not in occupied and d > best_dist:
            best, best_dist = nxt, d
    if best is None:
        return False
    monster.pos = best
    return True


def coward(game: Game, monster: Monster) -> None:
    """Imps fight until hurt, run away to recover, then return; cornered imps bite back."""
    if monster.fleeing and monster.hp >= RETURN_ABOVE * monster.max_hp:
        monster.fleeing = False
    elif not monster.fleeing and monster.hp < FLEE_BELOW * monster.max_hp:
        monster.fleeing = True
        if game.level.is_visible(monster.pos):
            game.log(f"The {monster.name} shrieks and flees!")
    if not monster.fleeing:
        chase(game, monster)
        return
    if game.turn % 2 == 0:
        monster.heal(1)
    if not step_away_from_player(game, monster) and adjacent_to_player(game, monster):
        game.monster_attacks(monster)


BREATH_COOLDOWN = 4


def boss(game: Game, monster: Monster) -> None:
    """The dragon claws adjacent targets and breathes fire along clear lines every few turns."""
    if monster.cooldown > 0:
        monster.cooldown -= 1
    if adjacent_to_player(game, monster):
        game.monster_attacks(monster)
        return
    if monster.cooldown == 0 and can_target(game, monster):
        monster.cooldown = BREATH_COOLDOWN
        game.monster_attacks(monster, power=monster.power - 1, verb="scorches")
        return
    step_toward_player(game, monster)


BEHAVIOURS: dict[str, Callable[[Game, Monster], None]] = {
    "chase": chase,
    "erratic": erratic,
    "ranged": ranged,
    "coward": coward,
    "boss": boss,
}
