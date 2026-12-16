from helpers import arena_game
from tiny_rogue.monsters import create_monster
from tiny_rogue.view import Draw, build_frame, map_rows, tile_cell


def test_unexplored_tiles_are_blank():
    g = arena_game()
    assert tile_cell(g, (30, 12)) is None
    assert map_rows(g)[12][30] == (" ", "plain")


def test_player_is_drawn_on_top_of_everything():
    g = arena_game()
    g.items[g.player.pos] = "potion_heal"
    assert tile_cell(g, g.player.pos) == ("@", "player")


def test_monsters_cover_items_and_items_cover_floor():
    g = arena_game()
    g.items[(7, 7)] = "potion_heal"
    g.items[(8, 7)] = "gold"
    g.monsters.append(create_monster("goblin", (7, 7)))
    assert tile_cell(g, (7, 7)) == ("g", "monster")
    assert tile_cell(g, (8, 7)) == ("$", "gold")
    assert tile_cell(g, (9, 7)) == (".", "floor")


def test_boss_has_its_own_style():
    g = arena_game()
    g.monsters.append(create_monster("dragon", (9, 7)))
    assert tile_cell(g, (9, 7)) == ("D", "boss")


def test_revealed_traps_show_and_hidden_ones_do_not():
    g = arena_game()
    g.traps[(7, 7)] = False
    g.traps[(8, 7)] = True
    assert tile_cell(g, (7, 7)) == (".", "floor")
    assert tile_cell(g, (8, 7)) == ("^", "trap")


def test_stairs_and_walls_use_distinct_styles():
    g = arena_game(width=20)
    g.player.pos = (14, 7)
    g._refresh_view()
    assert tile_cell(g, g.level.stairs_down) == (">", "stairs")
    assert tile_cell(g, (0, 7)) == ("#", "wall_dim")  # seen at the start, now only remembered
    g.player.pos = (2, 7)
    g._refresh_view()
    assert tile_cell(g, (0, 7)) == ("#", "wall")


def test_remembered_tiles_are_dimmed_and_hide_monsters_and_items():
    g = arena_game(width=40)
    g.items[(7, 7)] = "gold"
    assert tile_cell(g, (7, 7)) == ("$", "gold")
    g.player.pos = (30, 7)
    g._refresh_view()
    assert not g.level.is_visible((7, 7))
    assert tile_cell(g, (7, 7)) == (".", "floor_dim")  # loot is only drawn while in sight
    assert tile_cell(g, g.level.stairs_down)[1] in {"stairs", "stairs_dim"}


def test_frame_uses_style_runs_not_one_draw_per_tile():
    g = arena_game()
    draws = build_frame(g)
    assert all(isinstance(d, Draw) for d in draws)
    assert 0 < len(draws) < 150
    row7 = [d for d in draws if d.y == 7]
    assert any(len(d.text) > 3 for d in row7)
    assert any(d.text == "@" and d.style == "player" for d in row7)
