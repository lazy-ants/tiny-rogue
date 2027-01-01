"""Interactive layer: a thin controller between keys, the game engine and a ``Screen``.

All drawing goes through the ``Screen`` protocol, so the whole interactive loop can be driven
by a scripted fake in tests; only ``CursesScreen`` touches the terminal.
"""

from __future__ import annotations

import contextlib
import curses
from typing import Protocol

from . import view
from .game import Game
from .highscores import HighScores, entry_from_game
from .keys import Command, inventory_choice, is_cancel, parse_key
from .look import look_around
from .theme import COLOR_NAMES, THEME
from .view import Draw

QUIT_PROMPT = "Really quit? (y/n)"


class Screen(Protocol):
    def size(self) -> tuple[int, int]:
        """``(rows, cols)`` of the terminal."""

    def show(self, draws: list[Draw]) -> None:
        """Replace the whole screen with ``draws``."""

    def key(self) -> int:
        """Block until a key press and return its code."""


class App:
    def __init__(self, game: Game, screen: Screen, scores: HighScores | None = None) -> None:
        self.game = game
        self.screen = screen
        self.scores = scores or HighScores()
        self.overlay: list[Draw] = []

    # -- rendering ---------------------------------------------------------------------------
    def render(self, overlay: list[Draw] | None = None) -> None:
        rows, cols = self.screen.size()
        draws = view.build_frame(self.game, cols, rows)
        if overlay and cols >= view.MIN_COLS and rows >= view.MIN_ROWS:
            draws = [*draws, *overlay]
        self.screen.show(draws)

    # -- main loop ---------------------------------------------------------------------------
    def run(self) -> bool:
        """Play until the game ends or the player quits. Returns True if the game was finished."""
        self.game.log("Welcome, adventurer. Slay the dragon on depth 8. Press ? for help.")
        while not self.game.over:
            self.render()
            cmd = parse_key(self.screen.key())
            if cmd is None:
                continue
            if cmd.kind == "quit" and self._confirm_quit():
                return False
            self.handle(cmd)
        self._show_end()
        return True

    def handle(self, cmd: Command) -> None:
        g = self.game
        match cmd.kind:
            case "move":
                g.move_player(cmd.dx, cmd.dy)
            case "wait":
                g.wait()
            case "rest":
                g.rest()
            case "descend":
                g.go_down()
            case "drop":
                self._inventory(dropping=True)
            case "explore":
                g.auto_explore()
            case "inventory":
                self._inventory()
            case "look":
                self._pause(view.look_frame(look_around(g)))
            case "help":
                self._pause(view.help_frame())

    # -- modal screens -----------------------------------------------------------------------
    def _ask(self, overlay: list[Draw] | None = None) -> int:
        """Show ``overlay`` and wait for a key. A resized window is redrawn, it is not an answer."""
        while True:
            self.render(overlay)
            key = self.screen.key()
            cmd = parse_key(key)
            if cmd is None or cmd.kind != "redraw":
                return key

    def _pause(self, overlay: list[Draw]) -> None:
        self._ask(overlay)

    def _confirm_quit(self) -> bool:
        self.game.log(QUIT_PROMPT)
        return self._ask() in (ord("y"), ord("Y"))

    def _inventory(self, dropping: bool = False) -> None:
        key = self._ask(view.inventory_frame(self.game, dropping))
        slot = inventory_choice(key)
        # "i" closes the pack, but with nine or more items it is also the letter of one of them.
        in_use = slot is not None and slot < len(self.game.player.inventory)
        if slot is None or (is_cancel(key) and not in_use):
            return
        act = self.game.drop_item if dropping else self.game.use_item
        if not act(slot) and slot >= len(self.game.player.inventory):
            self.game.log("You have nothing in that slot.")

    def _show_end(self) -> None:
        rank, saved = None, True
        try:
            rank = self.scores.add(entry_from_game(self.game))
        except OSError:
            saved = False
        table = self.scores.load()
        self.render()
        self._pause(view.end_frame(self.game, rank, table, saved))


class CursesScreen:
    """``Screen`` backed by a curses window."""

    def __init__(self, stdscr) -> None:
        self.win = stdscr
        self.win.keypad(True)
        with contextlib.suppress(curses.error):
            curses.curs_set(0)
        self.attrs = self._build_attrs()

    @staticmethod
    def _build_attrs() -> dict[str, int]:
        """Pre-compute a curses attribute for every theme style (monochrome if no colours)."""
        colours = False
        if curses.has_colors():
            with contextlib.suppress(curses.error):
                curses.start_color()
                curses.use_default_colors()
                colours = True
        pairs: dict[str, int] = {}
        if colours:
            for number, name in enumerate(COLOR_NAMES):
                if name == "default":
                    continue
                with contextlib.suppress(curses.error):
                    curses.init_pair(number, getattr(curses, f"COLOR_{name.upper()}"), -1)
                    pairs[name] = curses.color_pair(number)
        attrs: dict[str, int] = {}
        for style, look in THEME.items():
            attr = pairs.get(look.fg, 0)
            attr |= curses.A_BOLD if look.bold else 0
            attr |= curses.A_DIM if look.dim else 0
            attr |= curses.A_REVERSE if look.reverse else 0
            attrs[style] = attr
        return attrs

    def size(self) -> tuple[int, int]:
        return self.win.getmaxyx()

    def show(self, draws: list[Draw]) -> None:
        self.win.erase()
        rows, cols = self.win.getmaxyx()
        for d in draws:
            if d.y >= rows or d.x >= cols:
                continue
            # writing the bottom-right cell raises after drawing it, so the error is expected
            with contextlib.suppress(curses.error):
                self.win.addstr(d.y, d.x, d.text[: cols - d.x], self.attrs.get(d.style, 0))
        self.win.refresh()

    def key(self) -> int:
        return self.win.getch()


def play(game: Game, scores: HighScores | None = None) -> bool:
    return curses.wrapper(lambda stdscr: App(game, CursesScreen(stdscr), scores).run())
