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
