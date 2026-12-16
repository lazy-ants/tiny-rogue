import random
from collections import Counter

import pytest

from tiny_rogue.monsters import MONSTERS, candidates, choose_template, create_monster


def test_templates_are_consistent():
    for key, t in MONSTERS.items():
        assert t.key == key
        assert len(t.glyph) == 1
        assert t.hp > 0 and t.power > 0 and t.xp > 0
        assert 1 <= t.min_depth <= t.max_depth
        assert t.speed >= 1 and t.attack_range >= 1
    assert len({t.glyph for t in MONSTERS.values()}) == len(MONSTERS)


def test_create_monster_copies_template_stats():
    m = create_monster("goblin", (3, 4))
    t = MONSTERS["goblin"]
    assert (m.hp, m.max_hp, m.power, m.defense) == (t.hp, t.hp, t.power, t.defense)
    assert m.pos == (3, 4) and m.behaviour == "chase" and not m.alerted


def test_ranged_template_has_range():
    assert create_monster("archer", (0, 0)).attack_range == 6


@pytest.mark.parametrize("depth", range(1, 9))
def test_every_depth_has_spawn_candidates_and_no_boss(depth):
    pool = candidates(depth)
    assert pool
    assert all(t.behaviour != "boss" for t in pool)


def test_depth_gates_monsters():
    assert {t.key for t in candidates(1)} == {"rat", "bat", "kobold"}
    assert "ogre" not in {t.key for t in candidates(4)}
    assert "rat" not in {t.key for t in candidates(6)}
    assert "troll" in {t.key for t in candidates(8)}


def test_choose_template_is_seeded_and_weighted():
    picks = Counter(choose_template(1, random.Random(i)).key for i in range(600))
    assert set(picks) == {"rat", "bat", "kobold"}
    assert picks["rat"] > picks["kobold"] * 0.8
    assert choose_template(2, random.Random(3)).key == choose_template(2, random.Random(3)).key


def test_choose_template_rejects_impossible_depth():
    with pytest.raises(ValueError):
        choose_template(99, random.Random(0))
