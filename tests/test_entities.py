from tiny_rogue.entities import (
    PLAYER_BASE_POWER,
    PLAYER_START_HP,
    Entity,
    Player,
)


def rat() -> Entity:
    return Entity(name="rat", glyph="r", pos=(1, 1), hp=5, max_hp=5, power=2, defense=0)


def test_take_damage_clamps_at_zero_and_reports_actual_loss():
    e = rat()
    assert e.take_damage(3) == 3 and e.hp == 2 and e.alive
    assert e.take_damage(10) == 2 and e.hp == 0 and not e.alive
    assert e.take_damage(4) == 0


def test_negative_damage_does_nothing():
    e = rat()
    assert e.take_damage(-5) == 0 and e.hp == 5


def test_heal_clamps_at_max():
    e = rat()
    e.take_damage(4)
    assert e.heal(10) == 4 and e.hp == e.max_hp
    assert e.heal(1) == 0


def test_default_attack_and_armor_follow_base_stats():
    e = rat()
    assert e.attack_power == 2 and e.armor_value == 0


def test_new_player_defaults():
    p = Player.new((4, 5))
    assert p.pos == (4, 5) and p.glyph == "@"
    assert p.hp == p.max_hp == PLAYER_START_HP
    assert p.power == PLAYER_BASE_POWER
    assert (p.level, p.xp, p.gold, p.kills) == (1, 0, 0, 0)
