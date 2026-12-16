import pytest

from helpers import arena_game
from tiny_rogue.game import Game


@pytest.mark.parametrize("seed", range(15))
def test_traps_are_hidden_walkable_and_away_from_the_start_room(seed):
    g = Game(seed)
    assert 1 <= len(g.traps) <= 2
    start_room = g.level.rooms[0]
    for pos, revealed in g.traps.items():
        assert not revealed
        assert g.level.walkable(pos) and not start_room.contains(pos)
        assert pos not in g.items and pos != g.level.stairs_down


def test_stepping_on_a_trap_hurts_and_reveals_it():
    g = arena_game()
    g.traps[(6, 7)] = False
    hp = g.player.hp
    g.move_player(1, 0)
    assert g.player.hp == hp - g.trap_damage()
    assert g.traps[(6, 7)] is True
    assert "Spikes" in g.messages[-1]


def test_trap_damage_scales_with_depth_and_can_kill():
    g = arena_game()
    assert g.trap_damage() == 3
    g.depth = 8
    assert g.trap_damage() == 7
    g.traps[(6, 7)] = False
    g.player.hp = 2
    g.move_player(1, 0)
    assert g.state == "dead" and g.killed_by == "a spike trap"


def test_traps_trigger_every_time_you_step_on_them():
    g = arena_game()
    g.traps[(6, 7)] = True
    g.player.max_hp = g.player.hp = 100
    g.move_player(1, 0)
    g.move_player(-1, 0)
    g.move_player(1, 0)
    assert g.player.hp == 100 - 2 * g.trap_damage()


def test_adjacent_traps_are_eventually_noticed_but_far_ones_are_not():
    g = arena_game()
    g.traps[(6, 7)] = False
    g.traps[(30, 3)] = False
    for _ in range(40):
        g.wait()
    assert g.traps[(6, 7)] is True
    assert g.traps[(30, 3)] is False
    assert any("notice a trap" in m for m in g.messages)


def test_mapping_scroll_reveals_all_traps():
    g = arena_game()
    g.traps[(30, 3)] = False
    g.player.inventory.append("scroll_mapping")
    g.use_item(0)
    assert g.traps[(30, 3)] is True


def test_new_floor_resets_traps():
    g = Game(2)
    old = dict(g.traps)
    g.player.pos = g.level.stairs_down
    g.descend()
    assert g.traps and g.traps != old
