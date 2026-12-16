from helpers import arena_game
from tiny_rogue.score import VICTORY_BONUS, compute_score, score_breakdown


def test_fresh_game_score_is_the_base_depth_and_level_points():
    g = arena_game()
    assert compute_score(g) == 100 + 0 + 25 + 0


def test_every_component_contributes():
    g = arena_game()
    g.depth = 4
    g.player.kills = 7
    g.player.level = 3
    g.player.gold = 120
    assert compute_score(g) == 400 + 70 + 75 + 120


def test_victory_adds_a_big_bonus_and_death_does_not():
    g = arena_game()
    base = compute_score(g)
    g.state = "dead"
    assert compute_score(g) == base
    g.state = "won"
    assert compute_score(g) == base + VICTORY_BONUS


def test_breakdown_sums_to_the_total_and_labels_rows():
    g = arena_game()
    g.state = "won"
    rows = score_breakdown(g)
    assert sum(points for _, points in rows) == compute_score(g)
    assert rows[0][0].startswith("Depth") and rows[-1][0] == "Victory"
