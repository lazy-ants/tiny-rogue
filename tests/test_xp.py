from helpers import arena_game
from tiny_rogue.entities import LEVEL_HP_GAIN, Player, xp_needed
from tiny_rogue.monsters import create_monster


def test_xp_thresholds_grow():
    assert xp_needed(1) == 20
    assert xp_needed(2) == 32
    assert all(xp_needed(n + 1) > xp_needed(n) for n in range(1, 10))


def test_gaining_xp_below_the_threshold_does_nothing_visible():
    p = Player.new((0, 0))
    assert p.gain_xp(19) == []
    assert (p.level, p.xp) == (1, 19)
    assert p.xp_to_next == 20


def test_level_up_carries_over_xp_and_boosts_stats():
    p = Player.new((0, 0))
    hp, mx = p.hp, p.max_hp
    assert p.gain_xp(25) == [2]
    assert p.level == 2 and p.xp == 5
    assert p.max_hp == mx + LEVEL_HP_GAIN and p.hp == hp + LEVEL_HP_GAIN
    assert p.power == 5  # even level: +1 power


def test_one_big_reward_can_grant_several_levels():
    p = Player.new((0, 0))
    assert p.gain_xp(20 + 32 + 44 + 5) == [2, 3, 4]
    assert p.xp == 5
    assert p.defense == 1  # level 3 gave +1 defense
    assert p.power == 4 + 2  # levels 2 and 4


def test_killing_monsters_awards_their_xp_and_announces_level_ups():
    g = arena_game()
    ogre = create_monster("ogre", (6, 7))
    ogre.hp = 1
    g.monsters.append(ogre)
    g.move_player(1, 0)
    assert g.player.level == 2 and g.player.xp == ogre.xp_value - 20
    assert any("level 2" in m for m in g.messages)


def test_level_up_does_not_fully_heal():
    g = arena_game()
    g.player.hp = 5
    rat = create_monster("troll", (6, 7))
    rat.hp = 1
    g.monsters.append(rat)
    g.move_player(1, 0)
    assert g.player.hp < g.player.max_hp
