from helpers import arena_game
from tiny_rogue.highscores import ScoreEntry
from tiny_rogue.view import MAP_COLS, MAP_ROWS, end_frame, format_scores, help_frame


def text(draws):
    return "\n".join(d.text for d in draws)


def entry(score, outcome="Killed by a rat"):
    return ScoreEntry(score, 3, 2, outcome, 1, "2026-01-01")


def test_format_scores_empty_and_populated():
    assert "No scores yet" in format_scores([])
    out = format_scores([entry(900, "Victory!"), entry(120)])
    lines = out.splitlines()
    assert len(lines) == 3 and lines[0].lstrip().startswith("#")
    assert "Victory!" in lines[1] and " 1 " in lines[1] and "120" in lines[2]


def test_death_screen_names_the_killer_and_lists_the_score():
    g = arena_game()
    g.state, g.killed_by = "dead", "a goblin"
    out = text(end_frame(g, None, []))
    assert "YOU DIED" in out and "Killed by a goblin on depth 1" in out
    assert "TOTAL" in out and "Not good enough" in out


def test_victory_screen_includes_the_bonus_row():
    g = arena_game()
    g.state = "won"
    out = text(end_frame(g, 1, [entry(2200, "Victory!")]))
    assert "VICTORY" in out and "dragon is slain" in out
    assert "Victory" in out and "2000" in out
    assert "New high score! You are number 1" in out


def test_table_marks_the_players_rank():
    g = arena_game()
    g.state, g.killed_by = "dead", "an ogre"
    table = [entry(500), entry(300), entry(100)]
    draws = end_frame(g, 2, table)
    marked = [d.text for d in draws if d.text.startswith(">")]
    assert len(marked) == 1 and "300" in marked[0]


def test_screens_fit_inside_the_map_area():
    g = arena_game()
    table = [entry(i * 100) for i in range(10)]
    frames = [help_frame()]
    for state in ("dead", "won"):  # victory adds a score row, the tallest case
        g.state, g.killed_by = state, "a troll"
        frames.append(end_frame(g, 3, table))
    for draws in frames:
        for d in draws:
            assert 0 <= d.y < MAP_ROWS and d.x + len(d.text) <= MAP_COLS


def test_help_lists_the_important_keys_and_symbols():
    out = text(help_frame())
    for needle in ["hjkl", "rest", "stairs", "inventory", "auto-explore", "hunger", "$ gold"]:
        assert needle in out


def test_help_is_not_cut_off():
    assert "…" not in text(help_frame())
