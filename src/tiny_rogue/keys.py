"""Keyboard bindings: raw key codes (as returned by ``getch``) to game commands."""

from __future__ import annotations

import curses
from dataclasses import dataclass

from .entities import INVENTORY_SIZE

ESCAPE = 27
CTRL_L = 12


@dataclass(frozen=True)
class Command:
    # move | wait | rest | descend | inventory | drop | explore | look | help | quit | redraw
    kind: str
    dx: int = 0
    dy: int = 0


_MOVES: dict[str, tuple[int, int]] = {
    "k": (0, -1),
    "j": (0, 1),
    "h": (-1, 0),
    "l": (1, 0),
    "y": (-1, -1),
    "u": (1, -1),
    "b": (-1, 1),
    "n": (1, 1),
    # numeric keypad (num lock on)
    "8": (0, -1),
    "2": (0, 1),
    "4": (-1, 0),
    "6": (1, 0),
    "7": (-1, -1),
    "9": (1, -1),
    "1": (-1, 1),
    "3": (1, 1),
}

_SPECIAL_MOVES: dict[int, tuple[int, int]] = {
    curses.KEY_UP: (0, -1),
    curses.KEY_DOWN: (0, 1),
    curses.KEY_LEFT: (-1, 0),
    curses.KEY_RIGHT: (1, 0),
    curses.KEY_HOME: (-1, -1),
    curses.KEY_PPAGE: (1, -1),
    curses.KEY_END: (-1, 1),
    curses.KEY_NPAGE: (1, 1),
    curses.KEY_A1: (-1, -1),
    curses.KEY_A3: (1, -1),
    curses.KEY_C1: (-1, 1),
    curses.KEY_C3: (1, 1),
}

_SIMPLE: dict[str, str] = {
    ".": "wait",
    "s": "wait",
    "5": "wait",
    "r": "rest",
    ">": "descend",
    "i": "inventory",
    "d": "drop",
    "x": "explore",
    ";": "look",
    "?": "help",
    "q": "quit",
}


def parse_key(key: int) -> Command | None:
    """Translate one key press; ``None`` means the key is not bound."""
    if key in _SPECIAL_MOVES:
        dx, dy = _SPECIAL_MOVES[key]
        return Command("move", dx, dy)
    if key == CTRL_L or key == curses.KEY_RESIZE:
        return Command("redraw")
    if not 0 <= key < 256:
        return None
    ch = chr(key)
    if ch in _MOVES:
        dx, dy = _MOVES[ch]
        return Command("move", dx, dy)
    kind = _SIMPLE.get(ch)
    return Command(kind) if kind else None


def inventory_choice(key: int) -> int | None:
    """Inventory slot letters: ``a`` is slot 0. Returns ``None`` for any other key."""
    if ord("a") <= key < ord("a") + INVENTORY_SIZE:
        return key - ord("a")
    return None


def is_cancel(key: int) -> bool:
    return key in (ESCAPE, ord("q"), ord("i"))
