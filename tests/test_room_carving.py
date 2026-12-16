from tiny_rogue.dungeon import carve_room
from tiny_rogue.level import Level
from tiny_rogue.room import Room
from tiny_rogue.tiles import Tile


def test_center_and_contains():
    r = Room(2, 3, 5, 4)
    assert r.center == (4, 5)
    assert r.contains((2, 3))
    assert r.contains((6, 6))
    assert not r.contains((7, 3))
    assert not r.contains((2, 7))


def test_points_cover_exactly_the_interior():
    pts = list(Room(1, 1, 3, 2).points())
    assert len(pts) == 6
    assert (1, 1) in pts and (3, 2) in pts


def test_intersects_respects_margin():
    a = Room(0, 0, 4, 4)
    assert a.intersects(Room(3, 3, 4, 4))  # overlap
    assert a.intersects(Room(4, 0, 4, 4), margin=1)  # touching
    assert a.intersects(Room(5, 0, 4, 4), margin=2)  # one gap tile, margin 2
    assert not a.intersects(Room(5, 0, 4, 4), margin=1)
    assert not a.intersects(Room(10, 10, 2, 2))


def test_carve_room_makes_floor_only_inside():
    lv = Level(12, 10)
    r = Room(2, 2, 4, 3)
    carve_room(lv, r)
    assert len(lv.floor_points()) == 12
    assert lv.get((2, 2)) == Tile.FLOOR
    assert lv.get((1, 2)) == Tile.WALL
    assert lv.get((6, 2)) == Tile.WALL
