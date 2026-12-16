import pytest

from tiny_rogue.level import Level
from tiny_rogue.tiles import Tile


def make() -> Level:
    return Level(10, 8)


def test_new_level_is_solid_wall():
    lv = make()
    assert lv.floor_points() == []
    assert lv.get((3, 3)) == Tile.WALL


def test_set_get_and_bounds():
    lv = make()
    lv.set((2, 2), Tile.FLOOR)
    assert lv.get((2, 2)) == Tile.FLOOR
    assert lv.walkable((2, 2))
    assert lv.in_bounds((9, 7))
    assert not lv.in_bounds((10, 0))
    assert lv.get((-1, -1)) == Tile.WALL
    with pytest.raises(IndexError):
        lv.set((10, 0), Tile.FLOOR)


def test_too_small_level_rejected():
    with pytest.raises(ValueError):
        Level(2, 10)


def test_neighbours_respect_walls_and_diagonal_squeeze():
    lv = make()
    for p in [(3, 3), (4, 4)]:
        lv.set(p, Tile.FLOOR)
    # (3,3) -> (4,4) squeezes between two walls: not allowed
    assert not lv.can_step((3, 3), (4, 4))
    assert lv.neighbours8((3, 3)) == []
    lv.set((4, 3), Tile.FLOOR)
    assert lv.can_step((3, 3), (4, 4))
    assert set(lv.neighbours4((4, 3))) == {(3, 3), (4, 4)}


def test_floor_points_lists_only_walkable():
    lv = make()
    lv.set((1, 1), Tile.FLOOR)
    lv.set((2, 1), Tile.STAIRS_DOWN)
    assert lv.floor_points() == [(1, 1), (2, 1)]
