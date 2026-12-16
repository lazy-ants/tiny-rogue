"""The turn engine: owns all game state and applies player actions."""

from __future__ import annotations

import random

from .dungeon import generate_level
from .entities import Player
from .geometry import add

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
        self.player = Player.new(self.level.start)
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
