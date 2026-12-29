from helpers import arena_game
from tiny_rogue.entities import HUNGRY_BELOW, WEAK_BELOW
from tiny_rogue.game import REGEN_INTERVAL
from tiny_rogue.monsters import create_monster


def test_hp_regenerates_slowly_while_fed():
    g = arena_game()
    g.player.hp = 10
    for _ in range(REGEN_INTERVAL * 3):
        g.wait()
    assert g.player.hp == 13


def test_no_regeneration_when_weak_or_starving():
    g = arena_game()
    g.player.hp = 10
    g.player.satiety = 50
    for _ in range(REGEN_INTERVAL * 3):
        g.wait()
    assert g.player.hp == 10


def test_regeneration_never_exceeds_max_hp():
    g = arena_game()
    for _ in range(REGEN_INTERVAL * 2):
        g.wait()
    assert g.player.hp == g.player.max_hp


def test_rest_heals_to_full_and_reports_turns_spent():
    g = arena_game()
    g.player.hp = g.player.max_hp - 2
    spent = g.rest()
    assert g.player.hp == g.player.max_hp
    assert REGEN_INTERVAL <= spent <= REGEN_INTERVAL * 2 + 1
    assert g.turn == spent


def test_rest_respects_the_turn_limit():
    g = arena_game()
    g.player.hp = 1
    assert g.rest(limit=5) == 5 and g.player.hp < g.player.max_hp


def test_rest_at_full_health_does_nothing():
    g = arena_game()
    assert g.rest() == 0 and g.turn == 0


def test_rest_is_refused_with_enemies_in_sight():
    g = arena_game()
    g.player.hp = 5
    g.monsters.append(create_monster("rat", (12, 7)))
    assert g.rest() == 0
    assert "enemies in sight" in g.messages[-1]
    assert g.turn == 0


def test_rest_is_interrupted_when_a_monster_appears():
    g = arena_game(width=60)
    g.player.hp = 1
    far = create_monster("rat", (30, 7))  # inside the 30-step hunting range
    far.alerted = True
    g.monsters.append(far)
    spent = g.rest()
    assert 0 < spent < 100
    assert g.enemies_in_sight()
    assert "comes into view" in g.messages[-1] or g.over


def test_rest_stops_when_the_game_is_over():
    g = arena_game()
    g.state = "dead"
    assert g.rest() == 0


def test_rest_stops_at_every_new_stage_of_hunger():
    for satiety, word in ((HUNGRY_BELOW, "hungry"), (WEAK_BELOW, "weak")):
        g = arena_game()
        g.player.hp = 10
        g.player.satiety = satiety + 2
        assert g.rest() == 3
        assert word in g.messages[-1]


def test_rest_never_starves_the_player():
    for satiety in (WEAK_BELOW - 1, 1, 0):
        g = arena_game()
        g.player.hp = 20
        g.player.satiety = satiety
        assert g.rest() == 0 and g.turn == 0
        assert g.player.hp == 20 and not g.over
        assert "too hungry" in g.messages[-1]


def test_rest_while_hungry_still_heals():
    g = arena_game()
    g.player.hp = g.player.max_hp - 1
    g.player.satiety = HUNGRY_BELOW - 1
    assert g.rest() > 0
    assert g.player.hp == g.player.max_hp


def test_resting_at_full_health_does_not_talk_about_food():
    g = arena_game()
    g.player.satiety = 0
    said = len(g.messages)
    assert g.rest() == 0 and len(g.messages) == said
