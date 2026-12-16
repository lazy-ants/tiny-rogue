from datetime import date

import pytest

from tiny_rogue import __version__
from tiny_rogue.config import Options, daily_seed, parse_args, resolve_seed


def test_daily_seed_is_stable_and_differs_between_days():
    d = date(2026, 3, 1)
    assert daily_seed(d) == daily_seed(date(2026, 3, 1))
    assert daily_seed(d) != daily_seed(date(2026, 3, 2))
    assert 0 <= daily_seed(d) < 2**48


def test_resolve_seed_priority():
    today = date(2026, 3, 1)
    assert resolve_seed(Options(seed=42), today) == 42
    assert resolve_seed(Options(daily=True), today) == daily_seed(today)
    assert resolve_seed(Options(seed=0), today) == 0  # zero is a valid explicit seed


def test_random_seeds_differ_between_calls():
    seeds = {resolve_seed(Options()) for _ in range(5)}
    assert len(seeds) > 1


def test_defaults():
    assert parse_args([]) == Options()


def test_parse_each_flag():
    assert parse_args(["--seed", "7"]).seed == 7
    assert parse_args(["--daily"]).daily
    assert parse_args(["--scores"]).scores
    o = parse_args(["--simulate", "50", "--seed", "100"])
    assert (o.simulate, o.seed) == (50, 100)


@pytest.mark.parametrize(
    "argv",
    [
        ["--seed", "x"],
        ["--simulate", "0"],
        ["--simulate", "-3"],
        ["--seed", "1", "--daily"],
        ["--simulate", "5", "--daily"],
        ["--bogus"],
    ],
)
def test_bad_arguments_exit_with_usage_error(argv, capsys):
    with pytest.raises(SystemExit) as exc:
        parse_args(argv)
    assert exc.value.code == 2
    assert "usage" in capsys.readouterr().err


def test_version_flag(capsys):
    with pytest.raises(SystemExit) as exc:
        parse_args(["--version"])
    assert exc.value.code == 0
    assert __version__ in capsys.readouterr().out
