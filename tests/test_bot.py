import pytest

from helpers import arena_game
from tiny_rogue.bot import Bot, play_bot_game
from tiny_rogue.monsters import create_monster


def test_bot_drinks_a_healing_potion_when_badly_hurt_in_a_fight():
    g = arena_game()
    g.player.hp = 8
    g.player.inventory.append("potion_heal")
    m = create_monster("goblin", (7, 7))
    m.alerted = True
    g.monsters.append(m)
    Bot().step(g)
    assert g.player.hp > 8 and "potion_heal" not in g.player.inventory


def test_bot_equips_better_gear_and_ignores_worse_gear():
    g = arena_game()
    g.player.inventory += ["axe", "dagger", "plate"]
    bot = Bot()
    for _ in range(4):
        bot.step(g)
    assert g.player.weapon == "axe" and g.player.armor == "plate"
    g.player.inventory.append("dagger")
    bot.step(g)
    assert g.player.weapon == "axe"


def test_bot_eats_when_hungry():
    g = arena_game()
    g.player.satiety = 200
    g.player.inventory.append("ration")
    Bot().step(g)
    assert g.player.satiety > 200


def test_bot_waits_for_approaching_melee_monsters_and_then_attacks():
    g = arena_game()
    m = create_monster("goblin", (10, 7))
    m.alerted = True
    g.monsters.append(m)
    start = g.player.pos
    bot = Bot()
    bot.step(g)
    assert g.player.pos == start  # held position
    for _ in range(30):
        bot.step(g)
        if m not in g.monsters:
            break
    assert m not in g.monsters


def test_bot_walks_towards_archers_instead_of_waiting():
    g = arena_game()
    a = create_monster("archer", (12, 7))
    a.alerted = True
    g.monsters.append(a)
    g.player.max_hp = g.player.hp = 500
    Bot().step(g)
    assert g.player.pos[0] > 5


def test_bot_explores_and_takes_the_stairs_in_an_empty_arena():
    g = arena_game()
    bot = Bot()
    for _ in range(600):
        if g.depth > 1:
            break
        bot.step(g)
    assert g.depth == 2


def test_bot_picks_up_visible_loot():
    g = arena_game()
    g.items[(9, 7)] = "gold"
    bot = Bot()
    for _ in range(10):
        bot.step(g)
    assert g.player.gold > 0


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_whole_bot_games_terminate_without_errors(seed):
    result = play_bot_game(seed, max_turns=3000)
    assert result.outcome in {"won", "dead", "timeout"}
    # the limit is checked between actions, and one rest can take 150 turns
    assert result.depth >= 1 and result.turns < 3000 + 150
    assert result.score >= 100


def test_bot_games_are_reproducible():
    assert play_bot_game(7, max_turns=1500) == play_bot_game(7, max_turns=1500)
