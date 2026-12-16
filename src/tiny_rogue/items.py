"""Item templates and the per-depth loot table."""

from __future__ import annotations

import random
from dataclasses import dataclass

POTION, SCROLL, WEAPON, ARMOR, FOOD, GOLD = "potion", "scroll", "weapon", "armor", "food", "gold"


@dataclass(frozen=True)
class ItemTemplate:
    key: str
    name: str
    glyph: str
    kind: str
    value: int  # heal amount, bonus, nutrition... depends on kind
    min_depth: int = 1
    weight: int = 1
    blurb: str = ""


ITEMS: dict[str, ItemTemplate] = {
    t.key: t
    for t in (
        ItemTemplate("potion_heal", "healing potion", "!", POTION, 15, 1, 10, "Restores 15 HP."),
        ItemTemplate("potion_might", "potion of might", "!", POTION, 1, 2, 3, "+1 power, forever."),
        ItemTemplate(
            "potion_vigor", "potion of vigor", "!", POTION, 6, 2, 3, "+6 max HP, forever."
        ),
        ItemTemplate("scroll_teleport", "scroll of teleport", "?", SCROLL, 0, 1, 5, "Blink away."),
        ItemTemplate(
            "scroll_mapping", "scroll of mapping", "?", SCROLL, 0, 1, 4, "Reveals the floor."
        ),
        ItemTemplate("scroll_fire", "scroll of fire", "?", SCROLL, 12, 3, 4, "Burns all in sight."),
        ItemTemplate("dagger", "dagger", "/", WEAPON, 1, 1, 6, "+1 power."),
        ItemTemplate("sword", "short sword", "/", WEAPON, 3, 2, 5, "+3 power."),
        ItemTemplate("axe", "battle axe", "/", WEAPON, 5, 4, 3, "+5 power."),
        ItemTemplate("leather", "leather armor", "[", ARMOR, 1, 1, 6, "+1 defense."),
        ItemTemplate("chain", "chain mail", "[", ARMOR, 2, 3, 4, "+2 defense."),
        ItemTemplate("plate", "plate armor", "[", ARMOR, 4, 5, 3, "+4 defense."),
        ItemTemplate("ration", "food ration", "%", FOOD, 450, 1, 8, "Restores 450 food."),
    )
}
GOLD_TEMPLATE = ItemTemplate("gold", "gold", "$", GOLD, 0, 1, 0, "Counts towards your score.")


def get(key: str) -> ItemTemplate:
    return GOLD_TEMPLATE if key == "gold" else ITEMS[key]


def loot_pool(depth: int) -> list[ItemTemplate]:
    return [t for t in ITEMS.values() if t.min_depth <= depth]


def choose_item(depth: int, rng: random.Random) -> ItemTemplate:
    pool = loot_pool(depth)
    return rng.choices(pool, weights=[t.weight for t in pool])[0]


def gold_amount(depth: int, rng: random.Random) -> int:
    return rng.randint(5, 15) * depth
