"""Things that live on the map."""

from __future__ import annotations

from dataclasses import dataclass, field

from . import items
from .geometry import Point

PLAYER_START_HP = 30
PLAYER_BASE_POWER = 4
PLAYER_BASE_DEFENSE = 0
INVENTORY_SIZE = 12
MAX_SATIETY = 1000
HUNGRY_BELOW = 300
WEAK_BELOW = 100


@dataclass(kw_only=True)
class Entity:
    name: str
    glyph: str
    pos: Point
    hp: int
    max_hp: int
    power: int
    defense: int

    @property
    def alive(self) -> bool:
        return self.hp > 0

    @property
    def attack_power(self) -> int:
        """Power used when attacking; subclasses add equipment bonuses."""
        return self.power

    @property
    def armor_value(self) -> int:
        return self.defense

    def take_damage(self, amount: int) -> int:
        """Apply damage, never dropping below zero. Returns the HP actually lost."""
        lost = max(0, min(amount, self.hp))
        self.hp -= lost
        return lost

    def heal(self, amount: int) -> int:
        """Restore HP up to the maximum. Returns the HP actually gained."""
        gained = max(0, min(amount, self.max_hp - self.hp))
        self.hp += gained
        return gained


@dataclass(kw_only=True)
class Player(Entity):
    level: int = 1
    xp: int = 0
    gold: int = 0
    kills: int = 0
    inventory: list[str] = field(default_factory=list)
    weapon: str | None = None
    armor: str | None = None
    satiety: int = MAX_SATIETY

    @property
    def attack_power(self) -> int:
        return self.power + (items.get(self.weapon).value if self.weapon else 0)

    @property
    def armor_value(self) -> int:
        return self.defense + (items.get(self.armor).value if self.armor else 0)

    @property
    def hunger(self) -> str:
        """``Fed`` -> ``Hungry`` -> ``Weak`` -> ``Starving`` (taking damage every turn)."""
        if self.satiety <= 0:
            return "Starving"
        if self.satiety < WEAK_BELOW:
            return "Weak"
        if self.satiety < HUNGRY_BELOW:
            return "Hungry"
        return "Fed"

    @classmethod
    def new(cls, pos: Point) -> Player:
        return cls(
            name="you",
            glyph="@",
            pos=pos,
            hp=PLAYER_START_HP,
            max_hp=PLAYER_START_HP,
            power=PLAYER_BASE_POWER,
            defense=PLAYER_BASE_DEFENSE,
        )


@dataclass(kw_only=True)
class Monster(Entity):
    key: str
    behaviour: str
    xp_value: int
    speed: int = 1  # acts once every ``speed`` turns
    attack_range: int = 1
    alerted: bool = False
    fleeing: bool = False
    cooldown: int = 0
