from tiny_rogue.dungeon import carve_room
from tiny_rogue.level import Level
from tiny_rogue.room import Room


def two_rooms() -> Level:
    lv = Level(40, 12)
    carve_room(lv, Room(1, 1, 6, 6))
    carve_room(lv, Room(25, 1, 6, 6))
    return lv


def test_nothing_known_initially():
    lv = two_rooms()
    assert not lv.is_visible((3, 3)) and not lv.is_explored((3, 3))


def test_update_fov_marks_visible_and_explored():
    lv = two_rooms()
    lv.update_fov((3, 3), 8)
    assert lv.is_visible((3, 3)) and lv.is_explored((3, 3))
    assert not lv.is_explored((27, 3))


def test_explored_is_remembered_after_leaving_sight():
    lv = two_rooms()
    lv.update_fov((3, 3), 8)
    seen = set(lv.visible)
    lv.update_fov((27, 3), 8)
    assert lv.visible.isdisjoint({(3, 3)})
    assert seen <= lv.explored  # still remembered
    assert lv.is_explored((27, 3))


def test_reveal_all_marks_floors_and_surrounding_walls_in_bounds():
    lv = two_rooms()
    lv.reveal_all()
    assert all(lv.is_explored(p) for p in lv.floor_points())
    assert lv.is_explored((0, 0))  # wall around the first room
    assert all(lv.in_bounds(p) for p in lv.explored)
    assert not lv.is_explored((15, 10))  # solid rock far from any floor
