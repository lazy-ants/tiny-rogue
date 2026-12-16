from helpers import arena_game
from tiny_rogue.game import Game
from tiny_rogue.tiles import Tile


def stand_on_stairs(g: Game) -> None:
    g.player.pos = g.level.stairs_down
    g._refresh_view()


def test_descending_away_from_stairs_is_refused_without_spending_a_turn():
    g = arena_game()
    assert not g.descend()
    assert g.depth == 1 and g.turn == 0
    assert "no stairs" in g.messages[-1]


def test_descending_builds_a_fresh_floor_and_places_the_player_at_its_start():
    g = Game(3)
    first_level = g.level
    stand_on_stairs(g)
    assert g.descend()
    assert g.depth == 2 and g.level is not first_level
    assert g.player.pos == g.level.start
    assert g.level.is_visible(g.player.pos)
    assert g.level.explored != first_level.explored  # memory does not leak between floors
    assert g.turn == 1
    assert "depth 2" in g.messages[-1]


def test_new_floor_has_its_own_monsters_and_loot():
    g = Game(4)
    old_monsters = list(g.monsters)
    stand_on_stairs(g)
    g.descend()
    assert g.monsters and not set(map(id, g.monsters)) & set(map(id, old_monsters))
    assert all(g.level.walkable(m.pos) for m in g.monsters)
    assert g.items
    assert g.level.get(g.level.stairs_down) == Tile.STAIRS_DOWN


def test_inventory_and_stats_carry_over():
    g = Game(5)
    g.player.inventory.append("potion_heal")
    g.player.gold = 40
    g.player.hp = 7
    stand_on_stairs(g)
    g.descend()
    assert g.player.inventory == ["potion_heal"] and g.player.gold == 40 and g.player.hp == 7


def test_descending_is_deterministic():
    def second_floor(seed):
        g = Game(seed)
        stand_on_stairs(g)
        g.descend()
        return g.level.floor_points(), [(m.key, m.pos) for m in g.monsters], dict(g.items)

    assert second_floor(9) == second_floor(9)


def test_the_last_floor_has_no_stairs_to_take():
    g = Game(6, max_depth=2)
    stand_on_stairs(g)
    g.descend()
    assert g.depth == 2
    assert g.level.stairs_down is None
    assert not g.descend()
    assert "no stairs" in g.messages[-1]


def test_cannot_descend_when_dead():
    g = Game(7)
    stand_on_stairs(g)
    g.state = "dead"
    assert not g.descend() and g.depth == 1
