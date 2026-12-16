import curses

import pytest

from tiny_rogue.entities import INVENTORY_SIZE
from tiny_rogue.keys import CTRL_L, ESCAPE, Command, inventory_choice, is_cancel, parse_key


@pytest.mark.parametrize(
    ("key", "delta"),
    [
        ("h", (-1, 0)), ("j", (0, 1)), ("k", (0, -1)), ("l", (1, 0)),
        ("y", (-1, -1)), ("u", (1, -1)), ("b", (-1, 1)), ("n", (1, 1)),
        ("4", (-1, 0)), ("2", (0, 1)), ("8", (0, -1)), ("6", (1, 0)),
        ("7", (-1, -1)), ("9", (1, -1)), ("1", (-1, 1)), ("3", (1, 1)),
    ],
)  # fmt: skip
def test_vi_and_numpad_movement(key, delta):
    assert parse_key(ord(key)) == Command("move", *delta)


@pytest.mark.parametrize(
    ("key", "delta"),
    [
        (curses.KEY_UP, (0, -1)), (curses.KEY_DOWN, (0, 1)),
        (curses.KEY_LEFT, (-1, 0)), (curses.KEY_RIGHT, (1, 0)),
        (curses.KEY_HOME, (-1, -1)), (curses.KEY_PPAGE, (1, -1)),
        (curses.KEY_END, (-1, 1)), (curses.KEY_NPAGE, (1, 1)),
    ],
)  # fmt: skip
def test_arrow_and_navigation_keys(key, delta):
    assert parse_key(key) == Command("move", *delta)


@pytest.mark.parametrize(
    ("key", "kind"),
    [(".", "wait"), ("s", "wait"), ("5", "wait"), ("r", "rest"), (">", "descend"),
     ("i", "inventory"), ("x", "explore"), (";", "look"), ("?", "help"), ("q", "quit")],
)  # fmt: skip
def test_action_keys(key, kind):
    assert parse_key(ord(key)) == Command(kind)


def test_redraw_keys():
    assert parse_key(CTRL_L) == Command("redraw")
    assert parse_key(curses.KEY_RESIZE) == Command("redraw")


@pytest.mark.parametrize("key", [-1, 0, ord("z"), ord("Q"), 300, 99999])
def test_unbound_keys_are_ignored(key):
    assert parse_key(key) is None


def test_movement_commands_are_unit_steps():
    for code in list(range(256)) + [curses.KEY_UP, curses.KEY_END]:
        cmd = parse_key(code)
        if cmd and cmd.kind == "move":
            assert max(abs(cmd.dx), abs(cmd.dy)) == 1


def test_inventory_letters_cover_exactly_the_pack_size():
    assert inventory_choice(ord("a")) == 0
    assert inventory_choice(ord("a") + INVENTORY_SIZE - 1) == INVENTORY_SIZE - 1
    assert inventory_choice(ord("a") + INVENTORY_SIZE) is None
    assert inventory_choice(ord("A")) is None and inventory_choice(ord("1")) is None


def test_cancel_keys():
    assert is_cancel(ESCAPE) and is_cancel(ord("i")) and is_cancel(ord("q"))
    assert not is_cancel(ord("a"))
