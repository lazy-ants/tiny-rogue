import random

from helpers import arena_game
from tiny_rogue.combat import CRIT_CHANCE, attack, roll_damage
from tiny_rogue.entities import Entity
from tiny_rogue.monsters import create_monster


def ent(hp=20, power=5, defense=0) -> Entity:
    return Entity(name="x", glyph="x", pos=(0, 0), hp=hp, max_hp=hp, power=power, defense=defense)


def test_damage_is_always_at_least_one_even_against_heavy_armor():
    rng = random.Random(0)
    for _ in range(200):
        dmg, _ = roll_damage(1, 50, rng)
        assert dmg >= 1


def test_damage_range_without_crit_is_power_minus_defense_plus_minus_one():
    rng = random.Random(1)
    normal = []
    for _ in range(500):
        dmg, crit = roll_damage(6, 2, rng)
        if not crit:
            normal.append(dmg)
    assert set(normal) == {3, 4, 5}


def test_crit_rate_is_roughly_configured_and_doubles_damage():
    rng = random.Random(2)
    crits = 0
    n = 4000
    for _ in range(n):
        dmg, crit = roll_damage(10, 0, rng)
        if crit:
            crits += 1
            assert dmg >= 18
    assert abs(crits / n - CRIT_CHANCE) < 0.03


def test_same_seed_same_fight():
    def fight(seed):
        rng = random.Random(seed)
        a, b = ent(power=4), ent(hp=30)
        out = []
        while b.alive:
            out.append(attack(a, b, rng))
        return out

    assert fight(9) == fight(9)


def test_attack_applies_damage_and_reports_kill_without_overkill():
    rng = random.Random(3)
    a, b = ent(power=50), ent(hp=7)
    res = attack(a, b, rng)
    assert res.killed and not b.alive
    assert res.damage == 7  # only the HP that was actually there


def test_the_killer_is_named_with_the_right_article():
    for key, name in (("ogre", "an ogre"), ("dragon", "an ancient dragon"), ("rat", "a rat")):
        g = arena_game()
        g.player.hp = 1
        g.monster_attacks(create_monster(key, (6, 7)), power=99)
        assert g.killed_by == name
