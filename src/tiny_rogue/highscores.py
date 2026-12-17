"""Persistent top-ten table stored as JSON."""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

from .score import compute_score

MAX_ENTRIES = 10


@dataclass(frozen=True)
class ScoreEntry:
    score: int
    depth: int
    level: int
    outcome: str  # "Victory!" or "Killed by a goblin"
    seed: int
    day: str  # ISO date


def default_path() -> Path:
    override = os.environ.get("TINY_ROGUE_SCORES")
    if override:
        return Path(override)
    base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "tiny-rogue" / "scores.json"


def entry_from_game(game, today: date | None = None) -> ScoreEntry:
    outcome = "Victory!" if game.state == "won" else f"Killed by {game.killed_by or 'unknown'}"
    return ScoreEntry(
        score=compute_score(game),
        depth=game.depth,
        level=game.player.level,
        outcome=outcome,
        seed=game.seed,
        day=(today or date.today()).isoformat(),
    )


def _is_valid(e: ScoreEntry) -> bool:
    """The file is user-editable: a wrong type would crash sorting or formatting later."""
    numbers = (e.score, e.depth, e.level, e.seed)
    return all(type(n) is int for n in numbers) and all(type(t) is str for t in (e.outcome, e.day))


class HighScores:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or default_path()

    def load(self) -> list[ScoreEntry]:
        """Entries best first. A missing or damaged file simply means an empty table,
        and single rows with wrong types are skipped."""
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            entries = [ScoreEntry(**row) for row in raw]
        except (OSError, ValueError, TypeError):
            return []
        valid = [e for e in entries if _is_valid(e)]
        return sorted(valid, key=lambda e: e.score, reverse=True)[:MAX_ENTRIES]

    def add(self, entry: ScoreEntry) -> int | None:
        """Insert an entry. Returns its 1-based rank, or ``None`` if it did not make the table."""
        entries = self.load()
        entries.append(entry)
        entries.sort(key=lambda e: e.score, reverse=True)  # stable: older entry wins ties
        entries = entries[:MAX_ENTRIES]
        if entry not in entries:
            return None
        self._write(entries)
        return entries.index(entry) + 1

    def _write(self, entries: list[ScoreEntry]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps([asdict(e) for e in entries], indent=2)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(payload)
            os.replace(tmp, self.path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
