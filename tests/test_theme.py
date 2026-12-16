import re
from pathlib import Path

from helpers import arena_game
from tiny_rogue import view
from tiny_rogue.highscores import ScoreEntry
from tiny_rogue.look import look_around
from tiny_rogue.monsters import create_monster
from tiny_rogue.theme import COLOR_NAMES, THEME, Look, look_for


def all_styles_emitted():
    g = arena_game()
    g.monsters += [create_monster("goblin", (8, 7)), create_monster("dragon", (9, 5))]
    g.items[(7, 6)] = "potion_heal"
    g.items[(7, 8)] = "gold"
    g.traps[(6, 8)] = True
    g.player.hp = 5
    g.player.satiety = 50
    g.messages = ["a", "b", "c"]
    g.level.update_fov((30, 7), 6)  # leave a remembered (dimmed) area behind
    g.player.pos = (30, 7)
    frames = [
        view.build_frame(g),
        view.inventory_frame(g),
        view.help_frame(),
        view.look_frame(look_around(g)),
    ]
    g.state, g.killed_by = "won", "x"
    frames.append(view.end_frame(g, 1, [ScoreEntry(1, 1, 1, "Victory!", 1, "d")]))
    return {d.style for f in frames for d in f}


def test_every_emitted_style_has_a_theme_entry():
    assert all_styles_emitted() <= set(THEME)


def test_every_style_literal_in_the_view_module_is_themed():
    source = Path(view.__file__).read_text()
    literals = set(re.findall(r'"((?:hud|log|overlay|wall|floor|stairs)[a-z_]*)"', source))
    assert literals <= set(THEME)


def test_theme_colours_are_known_names():
    assert {look.fg for look in THEME.values()} <= set(COLOR_NAMES)


def test_unknown_styles_fall_back_to_plain():
    assert look_for("nonsense") == Look()
    assert look_for("player").bold


def test_dim_and_bold_are_never_combined():
    assert not any(look.dim and look.bold for look in THEME.values())


def test_fog_of_war_is_visually_distinct_from_visible_tiles():
    assert THEME["wall"] != THEME["wall_dim"]
    assert THEME["floor"] != THEME["floor_dim"]
    assert THEME["monster"] != THEME["boss"]
