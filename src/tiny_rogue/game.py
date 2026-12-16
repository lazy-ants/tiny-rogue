"""The turn engine: owns all game state and applies player actions."""

from __future__ import annotations

import random

from .dungeon import generate_level
from .entities import Monster, Player
from .geometry import Point, add
from .level import Level
from .monsters import choose_template, create_monster

FOV_RADIUS = 8
MAX_DEPTH = 8


class Game:
    def __init__(self, seed: int, max_depth: int = MAX_DEPTH) -> None:
        self.seed = seed
        self.rng = random.Random(seed)
        self.max_depth = max_depth
        self.depth = 1
        self.turn = 0
        self.state = "playing"  # "playing" | "dead" | "won"
        self.messages: list[str] = []
        self.level = generate_level(self.rng)
        self.monsters: list[Monster] = []
        self.player = Player.new(self.level.start)
        self._populate(self.level)
        self._refresh_view()
        self.log("You enter the dungeon. Find the stairs down.")

    # -- helpers -----------------------------------------------------------------------------
    def log(self, text: str) -> None:
        self.messages.append(text)

    @property
    def over(self) -> bool:
        return self.state != "playing"

    def _refresh_view(self) -> None:
        self.level.update_fov(self.player.pos, FOV_RADIUS)

    def monster_at(self, pos: Point) -> Monster | None:
        for m in self.monsters:
            if m.pos == pos:
                return m
        return None

    def free_floor(self, level: Level, avoid_start_room: bool = True) -> list[Point]:
        """Walkable tiles without monsters, optionally excluding the arrival room and stairs."""
        start_room = level.rooms[0]
        taken = {m.pos for m in self.monsters}
        return [
            p
            for p in level.floor_points()
            if p not in taken
            and p != level.stairs_down
            and not (avoid_start_room and start_room.contains(p))
        ]

    def _populate(self, level: Level) -> None:
        """Scatter monsters suited to the current depth on a freshly generated floor."""
        count = min(12, 3 + self.depth + self.rng.randint(0, 2))
        for _ in range(count):
            spots = self.free_floor(level)
            if not spots:
                break
            template = choose_template(self.depth, self.rng)
            self.monsters.append(create_monster(template.key, self.rng.choice(spots)))

    # -- actions -----------------------------------------------------------------------------
    def move_player(self, dx: int, dy: int) -> bool:
        """Try to step (or later attack) in a direction. Returns True if a turn was spent."""
        if self.over:
            return False
        if (dx, dy) == (0, 0) or max(abs(dx), abs(dy)) > 1:
            raise ValueError(f"not a single step: {(dx, dy)}")
        target = add(self.player.pos, (dx, dy))
        if not self.level.can_step(self.player.pos, target):
            return False
        self.player.pos = target
        self.end_turn()
        return True

    def wait(self) -> bool:
        if self.over:
            return False
        self.end_turn()
        return True

    def end_turn(self) -> None:
        self.turn += 1
        self._refresh_view()
