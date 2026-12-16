"""Melee and ranged attack resolution."""

from __future__ import annotations

import random
from dataclasses import dataclass

from .entities import Entity

CRIT_CHANCE = 0.10
_SWING = (-1, 0, 0, 1)


@dataclass(frozen=True)
class AttackResult:
    damage: int
    crit: bool
    killed: bool


def roll_damage(power: int, defense: int, rng: random.Random) -> tuple[int, bool]:
    """Damage is ``power - defense`` plus a small swing, at least 1; crits double it."""
    damage = max(1, power - defense + rng.choice(_SWING))
    crit = rng.random() < CRIT_CHANCE
    if crit:
        damage *= 2
    return damage, crit


def attack(attacker: Entity, defender: Entity, rng: random.Random) -> AttackResult:
    damage, crit = roll_damage(attacker.attack_power, defender.armor_value, rng)
    dealt = defender.take_damage(damage)
    return AttackResult(damage=dealt, crit=crit, killed=not defender.alive)
