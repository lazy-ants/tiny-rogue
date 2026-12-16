import random

import pytest

from tiny_rogue.dungeon import carve_room, generate_level, place_stairs
from tiny_rogue.geometry import manhattan
from tiny_rogue.level import Level
from tiny_rogue.room import Room
from tiny_rogue.tiles import Tile


@pytest.mark.parametrize("seed", range(30))
def test_generated_levels_have_start_and_distinct_stairs(seed):
    lv = generate_level(random.Random(seed))
    assert lv.stairs_down is not None
    assert lv.get(lv.stairs_down) == Tile.STAIRS_DOWN
    assert lv.walkable(lv.start)
    assert lv.start != lv.stairs_down
    assert lv.start == lv.rooms[0].center


def test_stairs_are_in_the_farthest_room():
    lv = Level(40, 12)
    rooms = [Room(1, 1, 4, 4), Room(10, 1, 4, 4), Room(30, 6, 4, 4)]
    for r in rooms:
        carve_room(lv, r)
    lv.rooms = rooms
    place_stairs(lv)
    assert lv.stairs_down == rooms[2].center
    assert manhattan(lv.start, lv.stairs_down) > manhattan(lv.start, rooms[1].center)


def test_single_room_level_still_gets_stairs_elsewhere():
    lv = Level(20, 10)
    room = Room(2, 2, 8, 5)
    carve_room(lv, room)
    lv.rooms = [room]
    place_stairs(lv)
    assert lv.stairs_down is not None
    assert lv.stairs_down != lv.start
