import random

from helpers import arena_game
from tiny_rogue.combat import roll_damage
from tiny_rogue.entities import Player
from tiny_rogue.monsters import create_monster


def use_last(g, key):
    g.player.inventory.append(key)
    return g.use_item(len(g.player.inventory) - 1)


def test_unequipped_player_uses_base_stats():
    p = Player.new((0, 0))
    assert p.attack_power == p.power and p.armor_value == p.defense


def test_wielding_a_weapon_adds_its_bonus_and_leaves_the_pack():
    g = arena_game()
    base = g.player.attack_power
    use_last(g, "sword")
    assert g.player.weapon == "sword"
    assert g.player.attack_power == base + 3
    assert g.player.inventory == []


def test_wearing_armor_adds_defense():
    g = arena_game()
    use_last(g, "chain")
    assert g.player.armor == "chain" and g.player.armor_value == g.player.defense + 2


def test_swapping_returns_the_old_piece_to_the_same_slot_in_the_pack():
    g = arena_game()
    use_last(g, "dagger")
    g.player.inventory = ["potion_heal", "axe", "scroll_fire"]
    g.use_item(1)
    assert g.player.weapon == "axe"
    assert g.player.inventory == ["potion_heal", "dagger", "scroll_fire"]
    assert "stow" in g.messages[-1]


def test_weapon_and_armor_slots_are_independent():
    g = arena_game()
    use_last(g, "dagger")
    use_last(g, "leather")
    assert (g.player.weapon, g.player.armor) == ("dagger", "leather")


def test_equipment_changes_real_combat_damage():
    g = arena_game()
    use_last(g, "axe")
    rng = random.Random(1)
    dmg, _ = roll_damage(g.player.attack_power, 0, rng)
    assert dmg >= g.player.power  # axe makes every hit at least base power


def test_armor_reduces_monster_hits():
    def total_damage(armored: bool) -> int:
        g = arena_game(4)
        g.player.hp = g.player.max_hp = 10_000
        if armored:
            use_last(g, "plate")
        m = create_monster("goblin", (6, 7))
        m.alerted = True
        g.monsters.append(m)
        before = g.player.hp
        for _ in range(40):
            g.wait()
        return before - g.player.hp

    assert total_damage(True) < total_damage(False)
