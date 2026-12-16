from helpers import arena_game
from tiny_rogue.monsters import create_monster
from tiny_rogue.view import (
    HINTS,
    MIN_COLS,
    MIN_ROWS,
    SIDEBAR_WIDTH,
    SIDEBAR_X,
    bar,
    build_frame,
    fit,
    log_draws,
    sidebar_draws,
)


def text_of(draws):
    return "\n".join(d.text for d in draws)


def test_fit_truncates_with_an_ellipsis():
    assert fit("short", 10) == "short"
    assert fit("abcdefghij", 6) == "abcde…"
    assert len(fit("x" * 100, 19)) == 19


def test_bar_scales_and_clamps():
    assert bar(5, 10) == "#####-----"
    assert bar(0, 10) == "-" * 10 and bar(99, 10) == "#" * 10 and bar(-4, 10) == "-" * 10
    assert bar(1, 0) == "-" * 10
    assert len(bar(3, 7, width=4)) == 4


def test_sidebar_shows_core_stats_and_fits_its_column():
    g = arena_game()
    draws = sidebar_draws(g)
    text = text_of(draws)
    for expected in ["TINY ROGUE", "Depth 1/8", "HP 30/30", "Lv 1", "Fed", "fists", "Gold 0"]:
        assert expected in text
    assert all(d.x == SIDEBAR_X and len(d.text) <= SIDEBAR_WIDTH for d in draws)
    assert SIDEBAR_X + SIDEBAR_WIDTH <= MIN_COLS


def test_hp_style_tracks_health():
    g = arena_game()
    style = lambda: next(d.style for d in sidebar_draws(g) if d.text.startswith("HP"))  # noqa: E731
    assert style() == "hud_good"
    g.player.hp = 15
    assert style() == "hud_warn"
    g.player.hp = 5
    assert style() == "hud_danger"


def test_hunger_and_equipment_are_reflected():
    g = arena_game()
    g.player.satiety = 50
    g.player.weapon, g.player.armor = "sword", "chain"
    draws = sidebar_draws(g)
    assert any(d.text == "Weak" and d.style == "hud_danger" for d in draws)
    text = text_of(draws)
    assert "short sword" in text and "chain mail" in text


def test_visible_enemies_are_listed_with_hp():
    g = arena_game()
    m = create_monster("goblin", (8, 7))
    m.hp = 4
    g.monsters.append(m)
    g.monsters.append(create_monster("rat", (36, 12)))  # out of sight
    text = text_of(sidebar_draws(g))
    assert "g goblin 4/11" in text and "rat" not in text


def test_log_shows_the_last_three_messages_newest_highlighted():
    g = arena_game()
    g.messages = ["one", "two", "three", "four"]
    draws = log_draws(g)
    assert [d.text for d in draws] == ["two", "three", "four"]
    assert [d.style for d in draws] == ["log", "log", "log_new"]
    assert [d.y for d in draws] == [20, 21, 22]


def test_long_messages_are_truncated_to_the_screen_width():
    g = arena_game()
    g.messages = ["x" * 200]
    assert len(log_draws(g)[0].text) <= MIN_COLS - 1


def test_full_frame_has_map_hud_log_and_hints_without_overlap():
    g = arena_game()
    frame = build_frame(g)
    assert any(d.y == MIN_ROWS - 1 and d.text.startswith("move:") for d in frame)
    assert HINTS.startswith("move:")
    for d in frame:
        assert 0 <= d.y < MIN_ROWS and d.x >= 0 and d.x + len(d.text) <= MIN_COLS
    map_cells = {(d.y, d.x + i) for d in frame if d.y < 20 and d.x < 60 for i in range(len(d.text))}
    assert all(x < 60 for _, x in map_cells)


def test_small_terminals_get_a_resize_hint_instead_of_a_broken_frame():
    g = arena_game()
    frame = build_frame(g, 60, 20)
    assert len(frame) == 1 and "too small" in frame[0].text and "80x24" in frame[0].text


def test_key_hints_fit_in_one_terminal_row():
    assert len(HINTS) <= MIN_COLS - 1
