from helpers import arena_game
from tiny_rogue.entities import HUNGRY_BELOW, MAX_SATIETY, WEAK_BELOW, Player


def test_hunger_states_follow_the_thresholds():
    p = Player.new((0, 0))
    for sat, state in [
        (MAX_SATIETY, "Fed"),
        (HUNGRY_BELOW, "Fed"),
        (HUNGRY_BELOW - 1, "Hungry"),
        (WEAK_BELOW, "Hungry"),
        (WEAK_BELOW - 1, "Weak"),
        (1, "Weak"),
        (0, "Starving"),
    ]:
        p.satiety = sat
        assert p.hunger == state, sat


def test_every_turn_burns_one_unit_of_food():
    g = arena_game()
    g.wait()
    g.wait()
    assert g.player.satiety == MAX_SATIETY - 2


def test_each_hunger_stage_is_announced_exactly_once():
    g = arena_game()
    g.player.satiety = HUNGRY_BELOW
    g.wait()
    g.wait()
    assert sum("hungry" in m for m in g.messages) == 1
    g.player.satiety = WEAK_BELOW
    g.wait()
    assert sum("weak from hunger" in m for m in g.messages) == 1


def test_starvation_hurts_and_eventually_kills():
    g = arena_game()
    g.player.satiety = 1
    g.player.hp = 3
    for _ in range(5):
        g.wait()
    assert g.state == "dead" and g.killed_by == "starvation"
    assert g.player.satiety == 0


def test_eating_restores_food_and_consumes_the_ration():
    g = arena_game()
    g.player.satiety = 200
    g.player.inventory.append("ration")
    assert g.use_item(0)
    assert g.player.satiety == 200 + 450 - 1  # minus the turn spent eating
    assert not g.player.inventory


def test_eating_never_overfills():
    g = arena_game()
    g.player.satiety = MAX_SATIETY - 10
    g.player.inventory.append("ration")
    g.use_item(0)
    assert g.player.satiety == MAX_SATIETY - 1
    assert "full" in g.messages[-1]


def test_a_full_belly_lasts_a_long_time_but_not_forever():
    g = arena_game()
    g.player.max_hp = g.player.hp = 10_000
    for _ in range(MAX_SATIETY):
        g.wait()
    assert g.player.hunger == "Starving"
