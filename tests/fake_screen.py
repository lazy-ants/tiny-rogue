"""A scripted stand-in for the terminal used by interactive tests."""

from __future__ import annotations

from collections.abc import Iterable

from tiny_rogue.view import Draw


class OutOfKeys(Exception):
    """Raised when the app asks for more input than the script provides."""


class FakeScreen:
    def __init__(self, keys: Iterable[int | str], rows: int = 24, cols: int = 80) -> None:
        self.script = [ord(k) if isinstance(k, str) else k for k in keys]
        self.rows, self.cols = rows, cols
        self.frames: list[list[Draw]] = []

    def size(self) -> tuple[int, int]:
        return self.rows, self.cols

    def show(self, draws: list[Draw]) -> None:
        self.frames.append(list(draws))

    def key(self) -> int:
        if not self.script:
            raise OutOfKeys
        return self.script.pop(0)

    @property
    def last_text(self) -> str:
        return "\n".join(d.text for d in self.frames[-1])
