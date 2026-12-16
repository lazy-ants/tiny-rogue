import pytest

from tiny_rogue.game import Game
from tiny_rogue.monsters import candidates


@pytest.mark.parametrize("seed", range(25))
def test_monsters_spawn_in_valid_unique_places_away_from_the_start(seed):
    g = Game(seed)
    assert 5 <= len(g.monsters) <= 8  # depth 1: 4 + 1 + (0..3)
    spots = [m.pos for m in g.monsters]
    assert len(set(spots)) == len(spots)
    start_room = g.level.rooms[0]
    for m in g.monsters:
        assert g.level.walkable(m.pos)
        assert not start_room.contains(m.pos)
        assert m.pos != g.level.stairs_down
        assert m.key in {t.key for t in candidates(1)}


def test_spawning_is_deterministic_for_a_seed():
    a, b = Game(11), Game(11)
    assert [(m.key, m.pos) for m in a.monsters] == [(m.key, m.pos) for m in b.monsters]


def test_monster_at_lookup():
    g = Game(3)
    m = g.monsters[0]
    assert g.monster_at(m.pos) is m
    assert g.monster_at(g.player.pos) is None


def test_deeper_floors_have_more_monsters():
    g = Game(4)
    g.depth = 6
    g.monsters.clear()
    g._populate(g.level)
    assert 10 <= len(g.monsters) <= 13  # 4 + 6 + (0..3)
