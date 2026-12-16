from tiny_rogue.bot import RunResult
from tiny_rogue.simulate import SimStats, format_stats, simulate


def result(outcome="dead", depth=3, turns=500, score=400, killed_by="a goblin", seed=1):
    return RunResult(seed, outcome, depth, 2, 5, turns, score, killed_by)


def test_empty_stats_do_not_divide_by_zero():
    s = SimStats()
    assert s.win_rate == s.avg_depth == s.avg_turns == s.avg_score == 0.0
    assert "games:       0" in format_stats(s)


def test_stats_aggregate_outcomes_and_killers():
    s = SimStats()
    s.add(result("dead", 3, 100, 300, "a goblin"))
    s.add(result("dead", 5, 300, 500, "an ogre"))
    s.add(result("won", 8, 900, 2900, None))
    s.add(result("timeout", 2, 12000, 150, None))
    assert (s.games, s.wins, s.deaths, s.timeouts) == (4, 1, 2, 1)
    assert s.win_rate == 0.25
    assert s.avg_depth == 4.5 and s.avg_turns == 3325 and s.avg_score == 962.5
    assert s.killers == {"goblin": 1, "ogre": 1}
    assert s.depth_histogram == {3: 1, 5: 1, 8: 1, 2: 1}


def test_format_lists_histogram_and_killers():
    s = SimStats()
    for _ in range(3):
        s.add(result("dead", 4, killed_by="a goblin archer"))
    s.add(result("dead", 2, killed_by="starvation"))
    text = format_stats(s)
    assert "victories:   0 (0.0%)" in text
    assert "goblin archer: 3" in text and "starvation: 1" in text
    assert text.index(" 2 ") < text.index(" 4 ")


def test_simulate_is_reproducible_and_reports_each_game():
    seen = []
    a = simulate(3, first_seed=10, max_turns=400, on_result=seen.append)
    b = simulate(3, first_seed=10, max_turns=400)
    assert [r.seed for r in seen] == [10, 11, 12]
    assert a.games == 3 and a.total_turns == b.total_turns and a.total_score == b.total_score


def test_parallel_and_serial_runs_agree():
    serial = simulate(4, first_seed=20, max_turns=300)
    parallel = simulate(4, first_seed=20, jobs=2, max_turns=300)
    assert serial.total_turns == parallel.total_turns
    assert serial.depth_histogram == parallel.depth_histogram
    assert serial.killers == parallel.killers
