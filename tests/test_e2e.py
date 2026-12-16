"""End-to-end: drive the real interactive loop with scripted keys, headless and in a real pty."""

from __future__ import annotations

import contextlib
import os
import sys
import time

import pytest

from fake_screen import FakeScreen
from tiny_rogue import autoplay
from tiny_rogue.game import Game
from tiny_rogue.highscores import HighScores
from tiny_rogue.ui import App
from tiny_rogue.view import MIN_COLS, MIN_ROWS

KEY_FOR_DELTA = {
    (0, -1): "k", (0, 1): "j", (-1, 0): "h", (1, 0): "l",
    (-1, -1): "y", (1, -1): "u", (-1, 1): "b", (1, 1): "n",
}  # fmt: skip


class KeyboardPlayer(FakeScreen):
    """A scripted human: reads the game state and answers every prompt with real key presses."""

    def __init__(self, game: Game, limit: int = 8000) -> None:
        super().__init__([])
        self.game, self.limit, self.presses = game, limit, 0
        self.queue: list[str] = []

    def key(self) -> int:
        self.presses += 1
        if self.presses > self.limit:  # safety net: leave the game (quit, then confirm)
            return ord("q" if self.presses % 2 else "y")
        if not self.queue:
            self.queue = list(self.decide())
        return ord(self.queue.pop(0))

    def decide(self) -> str:
        g = self.game
        p = g.player
        if g.over:
            return " "  # any key dismisses the end screen
        enemies = g.enemies_in_sight()
        if p.hp <= p.max_hp * 0.4 and "potion_heal" in p.inventory:
            return "i" + chr(ord("a") + p.inventory.index("potion_heal"))
        if p.hunger != "Fed" and "ration" in p.inventory:
            return "i" + chr(ord("a") + p.inventory.index("ration"))
        near = [m for m in enemies if max(abs(m.pos[0] - p.pos[0]), abs(m.pos[1] - p.pos[1])) == 1]
        if near:
            m = near[0]
            return KEY_FOR_DELTA[(m.pos[0] - p.pos[0], m.pos[1] - p.pos[1])]
        if enemies:
            return "."
        if p.hp < p.max_hp * 0.6:
            return "r"
        # Explore while there is something to find, then head for the stairs (or the dragon).
        if autoplay.explore_path(g):
            return "x"
        return ">" if g.level.stairs_down else "x"


def test_a_scripted_player_can_use_every_screen_and_frames_always_fit(tmp_path):
    deepest = 0
    for seed in (1, 2, 3, 4):
        game = Game(seed)
        screen = KeyboardPlayer(game)
        App(game, screen, HighScores(tmp_path / "s.json")).run()
        assert len(screen.frames) > 50
        for frame in screen.frames:
            for d in frame:
                assert 0 <= d.y < MIN_ROWS and d.x >= 0 and d.x + len(d.text) <= MIN_COLS
        deepest = max(deepest, game.depth)
    assert deepest >= 3  # the keyboard path really plays the game, not just opens menus
    assert HighScores(tmp_path / "s.json").load()


def test_a_death_is_recorded_and_the_next_session_sees_it(tmp_path):
    scores = HighScores(tmp_path / "s.json")
    game = Game(11)
    game.player.hp = 1
    game.player.satiety = 0  # starvation kills on the next tick
    screen = FakeScreen("..")
    assert App(game, screen, scores).run() is True
    assert game.state == "dead" and game.killed_by == "starvation"
    table = HighScores(tmp_path / "s.json").load()
    assert [e.outcome for e in table] == ["Killed by starvation"]
    assert table[0].seed == 11


@pytest.mark.skipif(sys.platform == "win32", reason="curses + pty are POSIX only")
def test_real_terminal_smoke(tmp_path):
    import pty
    import select

    env = {
        **os.environ,
        "TERM": "xterm-256color",
        "TINY_ROGUE_SCORES": str(tmp_path / "s.json"),
        "PYTHONPATH": os.path.join(os.path.dirname(__file__), "..", "src"),
        "LINES": "24",
        "COLUMNS": "80",
    }
    pid, fd = pty.fork()
    if pid == 0:  # child: become the game
        os.execve(sys.executable, [sys.executable, "-m", "tiny_rogue", "--seed", "3"], env)

    def read_until(marker: bytes, timeout: float = 10.0) -> bytes:
        """Collect terminal output until ``marker`` appears (generous timeout for slow CI)."""
        out, end = b"", time.monotonic() + timeout
        while marker not in out and time.monotonic() < end:
            if select.select([fd], [], [], 0.1)[0]:
                try:
                    chunk = os.read(fd, 65536)
                except OSError:
                    break
                if not chunk:
                    break
                out += chunk
        return out

    try:
        import fcntl
        import struct
        import termios

        fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
        first = read_until(b"Depth 1/8")
        assert b"TINY ROGUE" in first and b"Depth 1/8" in first
        os.write(fd, b"?")
        assert b"Controls" in read_until(b"Controls")
        os.write(fd, b" ")  # closes help
        os.write(fd, b"q")
        assert b"Really quit?" in read_until(b"Really quit?")
        os.write(fd, b"y")
        assert b"Seed 3" in read_until(b"Seed 3")
        _, status = os.waitpid(pid, 0)
        assert os.WIFEXITED(status) and os.WEXITSTATUS(status) == 0
    finally:
        with contextlib.suppress(ProcessLookupError):
            os.kill(pid, 9)
        os.close(fd)
