"""Guards the difficulty curve using the autopilot as a yardstick.

The bot is deliberately simple, so these bounds are loose: they catch a change that makes the
game trivially easy, impossible, or crashes/hangs some seed, not small tuning differences.
Re-run ``tiny-rogue --simulate 200`` after touching monster, item or hunger numbers.
"""

from tiny_rogue.simulate import simulate


def test_bot_sometimes_wins_but_usually_does_not():
    stats = simulate(40, first_seed=5000, jobs=4)
    assert stats.timeouts == 0
    assert 0.05 <= stats.win_rate <= 0.65
    assert 5.0 <= stats.avg_depth <= 8.0


def test_early_floors_are_survivable_for_most_runs():
    stats = simulate(40, first_seed=7000, jobs=4)
    early_deaths = sum(n for depth, n in stats.depth_histogram.items() if depth <= 3)
    assert early_deaths / stats.games < 0.25
