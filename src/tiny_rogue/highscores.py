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
        and single rows that are not complete entries (wrong types, missing or
        unknown fields) are skipped."""
        try:
            entries, _ = self._read()
        except OSError:
            return []
        return sorted(entries, key=lambda e: e.score, reverse=True)[:MAX_ENTRIES]

    def _read(self) -> tuple[list[ScoreEntry], bool]:
        """The usable rows, and whether anything in the file could not be used.
        Raises ``OSError`` when the file exists but cannot be read."""
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(raw, list):
                raise TypeError("the table is not a list")
        except FileNotFoundError:
            return [], False
        except (ValueError, TypeError):
            return [], True
        valid = []
        for row in raw:
            try:
                entry = ScoreEntry(**row)
            except TypeError:  # not an object, or fields missing or unknown
                continue
            if _is_valid(entry):
                valid.append(entry)
        return valid, len(valid) < len(raw)

    def _set_aside(self) -> None:
        """Rename a damaged file so writing cannot destroy it. Earlier backups are kept."""
        backup = self.path.with_name(f"{self.path.name}.corrupt")
        number = 0
        while backup.exists():
            number += 1
            backup = self.path.with_name(f"{self.path.name}.corrupt.{number}")
        os.replace(self.path, backup)

    def add(self, entry: ScoreEntry) -> int | None:
        """Insert an entry. Returns its 1-based rank, or ``None`` if it did not make the table.
        A damaged file is set aside first; an unreadable one raises instead of being replaced."""
        entries, damaged = self._read()
        entries.sort(key=lambda e: e.score, reverse=True)
        entries.append(entry)
        entries.sort(key=lambda e: e.score, reverse=True)  # stable: older entry wins ties
        entries = entries[:MAX_ENTRIES]
        if entry not in entries:
            return None
        if damaged:
            self._set_aside()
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
