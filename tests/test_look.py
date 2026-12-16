import pytest

from fake_screen import FakeScreen, OutOfKeys
from helpers import arena_game
from tiny_rogue.look import direction, look_around
from tiny_rogue.monsters import create_monster
from tiny_rogue.tiles import Tile
from tiny_rogue.ui import App
from tiny_rogue.view import look_frame


@pytest.mark.parametrize(
    ("target", "expected"),
    [((5, 2), "north"), ((9, 7), "east"), ((5, 12), "south"), ((1, 7), "west"),
     ((8, 4), "north-east"), ((2, 10), "south-west"), ((4, 6), "north-west"),
     ((15, 8), "east"), ((6, 17), "south"), ((5, 7), "here")],
)  # fmt: skip
def test_direction_names(target, expected):
    assert direction((5, 7), target) == expected


def test_nothing_in_sight():
    g = arena_game()
    assert look_around(g) == []
    assert "nothing of interest" in " ".join(d.text for d in look_frame([]))


def test_monsters_are_described_with_hp_mood_and_distance():
    g = arena_game()
    rat = create_monster("rat", (8, 7))
    rat.alerted = True
    sleeper = create_monster("goblin", (5, 3))
    runner = create_monster("imp", (5, 8))
    runner.fleeing = True
    g.monsters += [sleeper, rat, runner]
    lines = look_around(g)
    assert lines[0].startswith("i imp") and "fleeing" in lines[0] and "1 step south" in lines[0]
    assert "rat" in lines[1] and "hunting you" in lines[1] and "3 steps east" in lines[1]
    assert "unaware" in lines[2] and "4 steps north" in lines[2]


def test_unseen_things_are_not_listed():
    g = arena_game(width=60)
    g.monsters.append(create_monster("ogre", (50, 7)))
    g.items[(55, 3)] = "gold"
    assert look_around(g) == []


def test_items_traps_and_stairs_are_listed_nearest_first():
    g = arena_game(width=20)
    g.items[(7, 7)] = "potion_heal"
    g.traps[(5, 8)] = True
    g.traps[(5, 9)] = False  # hidden: must not be revealed by looking
    g.level.stairs_down = (16, 7)
    g.level.set((16, 7), Tile.STAIRS_DOWN)
    g.player.pos = (14, 7)
    g._refresh_view()
    lines = look_around(g)
    assert lines[0].startswith("> stairs down") and "2 steps east" in lines[0]
    assert not any("spike" in line for line in lines)  # trap is out of sight here


def test_revealed_trap_shows_its_damage():
    g = arena_game()
    g.traps[(6, 8)] = True
    g.traps[(7, 8)] = False
    lines = look_around(g)
    assert lines == ["^ spike trap (3 damage), 1 step south-east"]


def test_look_key_opens_the_panel_and_costs_no_turn():
    g = arena_game()
    g.monsters.append(create_monster("rat", (9, 7)))
    screen = FakeScreen(";x")
    with pytest.raises(OutOfKeys):
        App(g, screen).run()
    text = " ".join(d.text for f in screen.frames for d in f)
    assert "You see:" in text and "rat" in text
    assert g.turn == 0
