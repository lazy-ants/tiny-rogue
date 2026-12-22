import json
from datetime import date

import pytest

from helpers import arena_game
from tiny_rogue.highscores import MAX_ENTRIES, HighScores, ScoreEntry, default_path, entry_from_game


def entry(score: int, seed: int = 1) -> ScoreEntry:
    return ScoreEntry(score, 3, 2, "Killed by a rat", seed, "2026-01-01")


def test_missing_file_is_an_empty_table(tmp_path):
    assert HighScores(tmp_path / "none.json").load() == []


def test_add_persists_and_ranks(tmp_path):
    hs = HighScores(tmp_path / "s.json")
    assert hs.add(entry(100)) == 1
    assert hs.add(entry(300)) == 1
    assert hs.add(entry(200)) == 2
    assert [e.score for e in HighScores(tmp_path / "s.json").load()] == [300, 200, 100]


def test_table_is_capped_and_low_scores_are_rejected(tmp_path):
    hs = HighScores(tmp_path / "s.json")
    for s in range(100, 100 + MAX_ENTRIES * 10, 10):
        hs.add(entry(s))
    assert len(hs.load()) == MAX_ENTRIES
    assert hs.add(entry(1)) is None
    assert min(e.score for e in hs.load()) == 100
    assert hs.add(entry(10_000)) == 1
    assert len(hs.load()) == MAX_ENTRIES


def test_equal_scores_keep_the_older_entry_ahead(tmp_path):
    hs = HighScores(tmp_path / "s.json")
    hs.add(entry(50, seed=1))
    assert hs.add(entry(50, seed=2)) == 2


def test_corrupt_files_are_ignored_and_replaced(tmp_path):
    p = tmp_path / "s.json"
    for junk in ["not json", "{}", '[{"score": 1}]', ""]:
        p.write_text(junk)
        assert HighScores(p).load() == []
    assert HighScores(p).add(entry(5)) == 1
    assert len(HighScores(p).load()) == 1


def test_parent_directories_are_created_and_no_temp_files_remain(tmp_path):
    p = tmp_path / "a" / "b" / "s.json"
    HighScores(p).add(entry(5))
    assert p.exists()
    assert [f.name for f in p.parent.iterdir()] == ["s.json"]


def test_default_path_honours_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("TINY_ROGUE_SCORES", str(tmp_path / "x.json"))
    assert default_path() == tmp_path / "x.json"
    monkeypatch.delenv("TINY_ROGUE_SCORES")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    assert default_path() == tmp_path / "tiny-rogue" / "scores.json"


def test_entry_from_game_describes_death_and_victory():
    g = arena_game()
    g.state, g.killed_by = "dead", "a goblin"
    e = entry_from_game(g, date(2026, 5, 1))
    assert e.outcome == "Killed by a goblin" and e.day == "2026-05-01" and e.seed == g.seed
    g.state = "won"
    assert entry_from_game(g).outcome == "Victory!"


def test_rows_with_wrong_types_are_skipped_and_do_not_break_adding(tmp_path):
    path = tmp_path / "s.json"
    good = {"score": 5, "depth": 1, "level": 1, "outcome": "x", "seed": 1, "day": "2026-01-01"}
    bad = [
        {**good, "score": "9"},
        {**good, "depth": None},
        {**good, "day": 3},
        {**good, "seed": True},
    ]
    path.write_text(json.dumps([good, *bad]), encoding="utf-8")

    table = HighScores(path)
    assert [e.score for e in table.load()] == [5]
    assert table.add(ScoreEntry(7, 2, 2, "Victory!", 2, "2026-01-02")) == 1
    assert [e.score for e in table.load()] == [7, 5]


def test_one_incomplete_row_does_not_discard_the_good_ones(tmp_path):
    path = tmp_path / "s.json"
    good = {"score": 5, "depth": 1, "level": 1, "outcome": "x", "seed": 1, "day": "2026-01-01"}
    missing = {k: v for k, v in good.items() if k != "seed"}
    path.write_text(
        json.dumps([good, missing, {**good, "extra": 1}, 7, "row", None]), encoding="utf-8"
    )

    table = HighScores(path)
    assert [e.score for e in table.load()] == [5]
    assert table.add(ScoreEntry(7, 2, 2, "Victory!", 2, "2026-01-02")) == 1
    assert [e.score for e in table.load()] == [7, 5]
    # the file held rows that could not be used, so the original is kept aside
    assert (tmp_path / "s.json.corrupt").exists()


@pytest.mark.parametrize(
    "content",
    [b"{not json", b"{}", b"\xff\xfe", b'[{"score": "9"}]'],
)
def test_a_damaged_table_is_set_aside_before_writing(tmp_path, content):
    path = tmp_path / "s.json"
    path.write_bytes(content)
    table = HighScores(path)
    assert table.load() == []
    assert path.read_bytes() == content  # reading changes nothing

    assert table.add(entry(7)) == 1
    assert (tmp_path / "s.json.corrupt").read_bytes() == content
    assert [e.score for e in table.load()] == [7]

    path.write_bytes(content)
    table.add(entry(8))
    assert (tmp_path / "s.json.corrupt.1").read_bytes() == content


def test_a_healthy_table_is_not_backed_up(tmp_path):
    table = HighScores(tmp_path / "s.json")
    table.add(entry(1))
    table.add(entry(2))
    assert [p.name for p in tmp_path.iterdir()] == ["s.json"]


def test_an_unreadable_table_is_not_replaced(tmp_path):
    path = tmp_path / "s.json"
    path.mkdir()  # reading a directory raises OSError on every platform
    with pytest.raises(OSError):
        HighScores(path).add(entry(1))
    assert path.is_dir()
