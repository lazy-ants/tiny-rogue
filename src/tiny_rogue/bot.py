"""A simple autopilot used for headless balance simulations.

It only uses the public ``Game`` API (no peeking at hidden state apart from item positions on
tiles it has already seen), so what it achieves is a fair, if unimaginative, yardstick.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import items
from .game import Game
from .geometry import Point, chebyshev
from .pathing import find_path, nearest

HEAL_BELOW = 0.4
REST_BELOW = 0.6
DIRS = {
    (0, -1),
    (1, -1),
    (1, 0),
    (1, 1),
    (0, 1),
    (-1, 1),
    (-1, 0),
    (-1, -1),
}


@dataclass
class Bot:
    """Stateless apart from a counter used to break out of pathological loops."""

    stuck: int = 0

    def step(self, game: Game) -> None:
        before = (game.turn, game.depth, game.player.pos)
        if not self._act(game) or (game.turn, game.depth, game.player.pos) == before:
            self.stuck += 1
            if game.turn == before[0]:
                game.wait()  # never let a failed action freeze the simulation
        else:
            self.stuck = 0

    # -- decision making ---------------------------------------------------------------------
    def _act(self, game: Game) -> bool:
        p = game.player
        enemies = [m for m in game.enemies_in_sight() if not m.fleeing]
        if self._maintain(game, enemies):
            return True
        if enemies:
            return self._fight(game, enemies)
        if p.hp < REST_BELOW * p.max_hp and p.satiety > 250 and game.rest() > 0:
            return True
        return self._explore_or_descend(game)

    def _maintain(self, game: Game, enemies) -> bool:
        p = game.player
        inv = p.inventory
        if p.hp <= HEAL_BELOW * p.max_hp and "potion_heal" in inv and (enemies or p.hp < 10):
            return game.use_item(inv.index("potion_heal"))
        if p.hunger != "Fed" and "ration" in inv:
            return game.use_item(inv.index("ration"))
        for key in ("potion_might", "potion_vigor"):
            if key in inv:
                return game.use_item(inv.index(key))
        for slot, kind in (("weapon", items.WEAPON), ("armor", items.ARMOR)):
            current = items.get(getattr(p, slot)).value if getattr(p, slot) else 0
            best = max(
                (k for k in inv if items.get(k).kind == kind),
                key=lambda k: items.get(k).value,
                default=None,
            )
            if best and items.get(best).value > current:
                return game.use_item(inv.index(best))
        return False

    def _fight(self, game: Game, enemies) -> bool:
        p = game.player
        inv = p.inventory
        if p.hp <= 0.3 * p.max_hp and "scroll_teleport" in inv:
            return game.use_item(inv.index("scroll_teleport"))
        if (len(enemies) >= 2 or any(m.behaviour == "boss" for m in enemies)) and (
            "scroll_fire" in inv
        ):
            return game.use_item(inv.index("scroll_fire"))
        adjacent = [
            m for m in enemies if chebyshev(m.pos, p.pos) == 1 and game.level.can_step(p.pos, m.pos)
        ]
        if adjacent:
            target = min(adjacent, key=lambda m: m.hp)
            return game.move_player(target.pos[0] - p.pos[0], target.pos[1] - p.pos[1])
        nearest_enemy = min(enemies, key=lambda m: chebyshev(m.pos, p.pos))
        shooters = any(m.attack_range > 1 for m in enemies)
        if not shooters and nearest_enemy.alerted and nearest_enemy.speed == 1:
            return game.wait()  # let melee monsters come to us and swing first
        return self._walk_to(game, nearest_enemy.pos)

    def _explore_or_descend(self, game: Game) -> bool:
        p, level = game.player, game.level
        loot = {pos for pos in game.items if level.is_explored(pos)}
        if loot:
            path = self._path(game, lambda q: q in loot)
            if path:
                return self._follow(game, path)
        frontier = self._path(game, lambda q: self._is_frontier(game, q))
        if frontier:
            return self._follow(game, frontier)
        if level.stairs_down is not None:
            if p.pos == level.stairs_down:
                return game.descend()
            return self._walk_to(game, level.stairs_down)
        boss = next((m for m in game.monsters if m.behaviour == "boss"), None)
        if boss is not None:
            if p.hp < 0.8 * p.max_hp and game.rest() > 0:
                return True
            return self._walk_to(game, boss.pos)
        return game.wait()

    # -- movement helpers --------------------------------------------------------------------
    def _is_frontier(self, game: Game, q: Point) -> bool:
        level = game.level
        if not level.is_explored(q) or not level.walkable(q):
            return False
        return any(
            level.in_bounds((q[0] + dx, q[1] + dy))
            and not level.is_explored((q[0] + dx, q[1] + dy))
            for dx, dy in DIRS
        )

    def _path(self, game: Game, predicate) -> list[Point] | None:
        hidden = {pos for pos, revealed in game.traps.items() if revealed}
        occupied = game.occupied()
        explored = game.level.explored
        guarded = lambda q: q in explored and predicate(q)  # noqa: E731
        return nearest(game.level, game.player.pos, guarded, blocked=hidden | occupied) or nearest(
            game.level, game.player.pos, guarded, blocked=occupied
        )

    def _walk_to(self, game: Game, goal: Point) -> bool:
        hidden = {pos for pos, revealed in game.traps.items() if revealed}
        path = find_path(game.level, game.player.pos, goal, hidden) or find_path(
            game.level, game.player.pos, goal
        )
        return self._follow(game, path) if path else game.wait()

    def _follow(self, game: Game, path: list[Point]) -> bool:
        if not path:
            return game.wait()
        nxt = path[0]
        pos = game.player.pos
        return game.move_player(nxt[0] - pos[0], nxt[1] - pos[1])


@dataclass(frozen=True)
class RunResult:
    seed: int
    outcome: str  # "won" | "dead" | "timeout"
    depth: int
    level: int
    kills: int
    turns: int
    score: int
    killed_by: str | None


def play_bot_game(seed: int, max_turns: int = 12_000) -> RunResult:
    from .score import compute_score

    game = Game(seed)
    bot = Bot()
    while not game.over and game.turn < max_turns:
        bot.step(game)
        if bot.stuck > 200:
            break
    outcome = game.state if game.over else "timeout"
    return RunResult(
        seed=seed,
        outcome=outcome,
        depth=game.depth,
        level=game.player.level,
        kills=game.player.kills,
        turns=game.turn,
        score=compute_score(game),
        killed_by=game.killed_by,
    )
