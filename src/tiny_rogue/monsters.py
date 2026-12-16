"""Monster templates and the per-depth spawn table."""

from __future__ import annotations

import random
from dataclasses import dataclass

from .entities import Monster
from .geometry import Point


@dataclass(frozen=True)
class MonsterTemplate:
    key: str
    name: str
    glyph: str
    hp: int
    power: int
    defense: int
    xp: int
    behaviour: str  # "chase" | "erratic" | "ranged" | "coward" | "boss"
    min_depth: int
    max_depth: int
    weight: int  # 0 means never spawned randomly
    speed: int = 1
    attack_range: int = 1


MONSTERS: dict[str, MonsterTemplate] = {
    t.key: t
    for t in (
        MonsterTemplate("rat", "rat", "r", 4, 2, 0, 3, "chase", 1, 3, 10),
        MonsterTemplate("bat", "bat", "b", 3, 2, 0, 3, "erratic", 1, 5, 8),
        MonsterTemplate("kobold", "kobold", "k", 7, 3, 0, 5, "chase", 1, 4, 8),
        MonsterTemplate("goblin", "goblin", "g", 11, 5, 1, 8, "chase", 2, 6, 8),
        MonsterTemplate("archer", "goblin archer", "a", 7, 5, 0, 9, "ranged", 3, 8, 6, 1, 6),
        MonsterTemplate("imp", "imp", "i", 8, 4, 0, 10, "coward", 3, 7, 5),
        MonsterTemplate("ogre", "ogre", "O", 26, 8, 2, 20, "chase", 5, 8, 4, 2),
        MonsterTemplate("troll", "troll", "T", 34, 9, 3, 30, "chase", 7, 8, 3),
        MonsterTemplate("dragon", "ancient dragon", "D", 100, 12, 5, 100, "boss", 8, 8, 0, 1, 6),
    )
}


def create_monster(key: str, pos: Point) -> Monster:
    t = MONSTERS[key]
    return Monster(
        name=t.name,
        glyph=t.glyph,
        pos=pos,
        hp=t.hp,
        max_hp=t.hp,
        power=t.power,
        defense=t.defense,
        key=t.key,
        behaviour=t.behaviour,
        xp_value=t.xp,
        speed=t.speed,
        attack_range=t.attack_range,
    )


def candidates(depth: int) -> list[MonsterTemplate]:
    return [t for t in MONSTERS.values() if t.weight > 0 and t.min_depth <= depth <= t.max_depth]


def choose_template(depth: int, rng: random.Random) -> MonsterTemplate:
    pool = candidates(depth)
    if not pool:
        raise ValueError(f"no monsters can spawn at depth {depth}")
    return rng.choices(pool, weights=[t.weight for t in pool])[0]
