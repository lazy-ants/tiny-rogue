import json

import pytest

from tiny_rogue import cli
from tiny_rogue.highscores import HighScores, ScoreEntry


def test_scores_flag_prints_the_table(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("TINY_ROGUE_SCORES", str(tmp_path / "s.json"))
    assert cli.main(["--scores"]) == 0
    assert "No scores yet" in capsys.readouterr().out
    HighScores().add(ScoreEntry(777, 5, 4, "Victory!", 1, "2026-01-01"))
    cli.main(["--scores"])
    assert "777" in capsys.readouterr().out


def test_simulate_flag_prints_statistics(capsys):
    assert cli.main(["--simulate", "2", "--seed", "5"]) == 0
    out = capsys.readouterr().out
    assert "games:       2" in out and "avg depth" in out


def test_refuses_to_start_without_a_terminal(capsys):
    assert cli.main([]) == 1  # pytest's stdin/stdout are not ttys
    assert "interactive terminal" in capsys.readouterr().err


def test_bad_flags_exit_with_usage():
    with pytest.raises(SystemExit):
        cli.main(["--nonsense"])


def test_scores_as_json(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("TINY_ROGUE_SCORES", str(tmp_path / "s.json"))
    cli.main(["--scores", "--json"])
    assert json.loads(capsys.readouterr().out) == []
    HighScores().add(ScoreEntry(777, 5, 4, "Victory!", 1, "2026-01-01"))
    cli.main(["--scores", "--json"])
    assert json.loads(capsys.readouterr().out) == [
        {
            "score": 777,
            "depth": 5,
            "level": 4,
            "outcome": "Victory!",
            "seed": 1,
            "day": "2026-01-01",
        }
    ]


def test_simulate_as_json_is_consistent_and_reproducible(capsys):
    argv = ["--simulate", "3", "--seed", "5", "--json"]
    assert cli.main(argv) == 0
    first = json.loads(capsys.readouterr().out)
    assert first["games"] == 3 and first["first_seed"] == 5
    assert first["wins"] + first["deaths"] + first["timeouts"] == 3
    assert sum(first["games_by_depth"].values()) == 3
    assert sum(first["killers"].values()) == first["deaths"]
    cli.main(argv)
    assert json.loads(capsys.readouterr().out) == first


def test_json_alone_is_a_usage_error(capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--json"])
    assert exc.value.code == 2
    assert "--json needs" in capsys.readouterr().err


def test_ctrl_c_quits_without_a_traceback_and_still_prints_the_seed(monkeypatch, capsys):
    def interrupted(game):
        raise KeyboardInterrupt

    monkeypatch.setattr("sys.stdin.isatty", lambda: True, raising=False)
    monkeypatch.setattr("sys.stdout.isatty", lambda: True, raising=False)
    monkeypatch.setattr(cli.ui, "play", interrupted)
    assert cli.main(["--seed", "42"]) == 130
    assert "Seed 42" in capsys.readouterr().out
