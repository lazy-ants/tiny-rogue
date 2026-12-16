import pytest

from fake_screen import FakeScreen, OutOfKeys
from helpers import arena_game
from tiny_rogue import autoplay
from tiny_rogue.bot import Bot
from tiny_rogue.entities import INVENTORY_SIZE
from tiny_rogue.keys import parse_key
from tiny_rogue.ui import App


def test_dropping_puts_the_item_underfoot_and_spends_a_turn():
    g = arena_game()
    g.player.inventory = ["dagger", "ration"]
    assert g.drop_item(0)
    assert g.items[g.player.pos] == "dagger" and g.player.inventory == ["ration"]
    assert g.turn == 1 and "You drop the dagger" in g.messages[-1]


def test_cannot_drop_onto_another_item_or_from_an_empty_slot():
    g = arena_game()
    g.player.inventory = ["dagger"]
    g.items[g.player.pos] = "gold"
    assert not g.drop_item(0) and g.player.inventory == ["dagger"] and g.turn == 0
    assert "no room" in g.messages[-1]
    assert not g.drop_item(5) and not g.drop_item(-1)


def test_dropped_items_are_not_fetched_again_by_auto_explore():
    g = arena_game()
    g.player.inventory = ["dagger"]
    g.drop_item(0)
    g.move_player(1, 0)
    g.move_player(1, 0)
    assert autoplay.loot_path(g) is None


def test_items_left_because_the_pack_is_full_do_not_trap_auto_explore():
    g = arena_game()
    g.player.inventory = ["ration"] * INVENTORY_SIZE
    g.items[(6, 7)] = "sword"
    for _ in range(20):
        if g.auto_explore() == 0:
            break
    else:
        pytest.fail("auto-explore never settled: it keeps walking back to the item")
    assert g.player.inventory.count("ration") == INVENTORY_SIZE
    assert (6, 7) in g.declined and autoplay.loot_path(g) is None


def test_standing_on_an_item_does_not_make_it_a_target():
    g = arena_game()
    g.items[g.player.pos] = "sword"
    assert autoplay.loot_path(g) is None


def test_declined_items_reset_on_a_new_floor():
    g = arena_game()
    g.declined.add((3, 3))
    g.player.pos = g.level.stairs_down
    g.descend()
    assert g.declined == set()


def test_drop_key_and_ui_flow():
    assert parse_key(ord("d")).kind == "drop"
    g = arena_game()
    g.player.inventory = ["dagger", "ration"]
    screen = FakeScreen("db")
    app = App(g, screen)
    with pytest.raises(OutOfKeys):
        app.run()
    assert g.player.inventory == ["dagger"] and g.items[g.player.pos] == "ration"
    assert any("Drop which item?" in " ".join(d.text for d in f) for f in screen.frames)


def test_drop_with_a_bad_letter_is_harmless():
    g = arena_game()
    g.player.inventory = ["dagger"]
    with pytest.raises(OutOfKeys):
        App(g, FakeScreen("dc")).run()
    assert g.player.inventory == ["dagger"] and "nothing in that slot" in g.messages[-1]


def test_bot_sheds_spare_gear_when_the_pack_is_nearly_full():
    g = arena_game()
    g.player.weapon = "axe"
    g.player.inventory = ["dagger"] + ["potion_vigor"] * 0 + ["scroll_fire"] * (INVENTORY_SIZE - 1)
    Bot().step(g)
    assert "dagger" not in g.player.inventory and g.items[g.player.pos] == "dagger"
