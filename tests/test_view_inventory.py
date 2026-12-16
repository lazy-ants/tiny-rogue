from helpers import arena_game
from tiny_rogue.entities import INVENTORY_SIZE
from tiny_rogue.view import MAP_COLS, MAP_ROWS, inventory_frame


def text(draws):
    return "\n".join(d.text for d in draws)


def test_empty_pack_message():
    g = arena_game()
    out = text(inventory_frame(g))
    assert "Your pack is empty." in out
    assert "Wielding: nothing" in out and "Wearing:  nothing" in out
    assert f"Pack: 0/{INVENTORY_SIZE}" in out


def test_items_are_lettered_in_order_with_descriptions():
    g = arena_game()
    g.player.inventory = ["potion_heal", "scroll_fire", "ration"]
    lines = [d.text for d in inventory_frame(g) if d.style == "overlay" and ")" in d.text]
    assert lines[0].startswith("a) healing potion") and "Restores 15 HP." in lines[0]
    assert lines[1].startswith("b) scroll of fire")
    assert lines[2].startswith("c) food ration")


def test_equipment_summary_includes_bonuses():
    g = arena_game()
    g.player.weapon, g.player.armor = "axe", "plate"
    out = text(inventory_frame(g))
    assert "Wielding: battle axe (+5)" in out and "Wearing:  plate armor (+4)" in out


def test_overlay_stays_inside_the_map_area_and_covers_it_with_a_blank_panel():
    g = arena_game()
    g.player.inventory = ["dagger"] * INVENTORY_SIZE
    draws = inventory_frame(g)
    for d in draws:
        assert 0 <= d.y < MAP_ROWS and d.x + len(d.text) <= MAP_COLS
    blanks = [d for d in draws if d.text.strip() == "" and d.style == "overlay"]
    assert len(blanks) >= INVENTORY_SIZE  # panel background rows are drawn first


def test_full_pack_fits_on_screen():
    g = arena_game()
    g.player.inventory = ["potion_heal"] * INVENTORY_SIZE
    assert max(d.y for d in inventory_frame(g)) < MAP_ROWS
