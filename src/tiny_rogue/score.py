"""Scoring."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .game import Game

VICTORY_BONUS = 2000


def score_breakdown(game: Game) -> list[tuple[str, int]]:
    """Itemised score so the end screen can show where the points came from."""
    p = game.player
    rows = [
        (f"Depth {game.depth}", game.depth * 100),
        (f"{p.kills} kills", p.kills * 10),
        (f"Level {p.level}", p.level * 25),
        ("Gold", p.gold),
    ]
    if game.state == "won":
        rows.append(("Victory", VICTORY_BONUS))
    return rows


def compute_score(game: Game) -> int:
    return sum(points for _, points in score_breakdown(game))
