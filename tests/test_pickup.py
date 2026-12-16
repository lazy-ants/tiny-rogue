import pytest

from helpers import arena_game
from tiny_rogue.entities import INVENTORY_SIZE
from tiny_rogue.game import Game


@pytest.mark.parametrize("seed", range(15))
def test_floors_get_loot_on_unique_walkable_tiles(seed):
    g = Game(seed)
    assert 3 <= len(g.items) <= 7
    for pos, key in g.items.items():
        assert g.level.walkable(pos)
        assert pos != g.level.stairs_down
        assert g.monster_at(pos) is None
        assert key


def test_loot_generation_is_deterministic():
    assert Game(8).items == Game(8).items


def test_walking_over_an_item_picks_it_up():
    g = arena_game()
    g.items[(6, 7)] = "potion_heal"
    g.move_player(1, 0)
    assert g.player.inventory == ["potion_heal"]
    assert (6, 7) not in g.items
    assert "healing potion" in g.messages[-1]


def test_gold_goes_straight_to_the_purse():
    g = arena_game()
    g.items[(6, 7)] = "gold"
    g.move_player(1, 0)
    assert g.player.gold > 0 and not g.player.inventory
    assert "gold" in g.messages[-1]


def test_full_pack_leaves_the_item_on_the_floor():
    g = arena_game()
    g.player.inventory = ["dagger"] * INVENTORY_SIZE
    g.items[(6, 7)] = "potion_heal"
    g.move_player(1, 0)
    assert len(g.player.inventory) == INVENTORY_SIZE
    assert g.items[(6, 7)] == "potion_heal"
    assert "full" in g.messages[-1]


def test_gold_is_still_taken_with_a_full_pack():
    g = arena_game()
    g.player.inventory = ["dagger"] * INVENTORY_SIZE
    g.items[(6, 7)] = "gold"
    g.move_player(1, 0)
    assert g.player.gold > 0 and (6, 7) not in g.items
