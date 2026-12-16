import random
from collections import Counter

import pytest

from tiny_rogue import items
from tiny_rogue.items import ITEMS, choose_item, gold_amount, loot_pool


def test_templates_are_consistent():
    for key, t in ITEMS.items():
        assert t.key == key
        assert len(t.glyph) == 1
        assert t.weight > 0 and t.min_depth >= 1
        assert t.kind in {items.POTION, items.SCROLL, items.WEAPON, items.ARMOR, items.FOOD}
        assert t.blurb


def test_glyph_conventions_follow_the_kind():
    by_kind = {
        k: {t.glyph for t in ITEMS.values() if t.kind == k}
        for k in {t.kind for t in ITEMS.values()}
    }
    assert by_kind[items.POTION] == {"!"}
    assert by_kind[items.SCROLL] == {"?"}
    assert by_kind[items.WEAPON] == {"/"}
    assert by_kind[items.ARMOR] == {"["}
    assert by_kind[items.FOOD] == {"%"}
    assert items.GOLD_TEMPLATE.glyph == "$"


def test_get_resolves_gold_and_regular_keys():
    assert items.get("gold").kind == items.GOLD
    assert items.get("dagger").kind == items.WEAPON
    with pytest.raises(KeyError):
        items.get("nope")


def test_loot_is_depth_gated():
    shallow = {t.key for t in loot_pool(1)}
    assert "dagger" in shallow and "plate" not in shallow and "axe" not in shallow
    assert {"plate", "axe", "scroll_fire"} <= {t.key for t in loot_pool(8)}


def test_choose_item_is_seeded_and_favours_common_items():
    picks = Counter(choose_item(1, random.Random(i)).key for i in range(500))
    assert picks["potion_heal"] > picks["scroll_mapping"]
    assert choose_item(3, random.Random(4)) == choose_item(3, random.Random(4))


def test_gold_scales_with_depth():
    rng = random.Random(0)
    shallow = max(gold_amount(1, rng) for _ in range(50))
    deep = min(gold_amount(8, rng) for _ in range(50))
    assert shallow <= 15 and deep >= 40
