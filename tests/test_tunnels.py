import pytest

from tiny_rogue.dungeon import carve_h_tunnel, carve_room, carve_v_tunnel, connect_rooms
from tiny_rogue.level import Level
from tiny_rogue.room import Room


def reachable(level: Level, start, goal) -> bool:
    seen, stack = {start}, [start]
    while stack:
        cur = stack.pop()
        if cur == goal:
            return True
        for n in level.neighbours4(cur):
            if n not in seen:
                seen.add(n)
                stack.append(n)
    return False


def test_straight_tunnels_are_inclusive_and_order_independent():
    lv = Level(10, 10)
    carve_h_tunnel(lv, 6, 2, 4)
    carve_v_tunnel(lv, 8, 5, 3)
    floor = set(lv.floor_points())
    assert {(x, 4) for x in range(2, 7)} <= floor
    assert {(3, y) for y in range(5, 9)} <= floor


@pytest.mark.parametrize("horizontal_first", [True, False])
def test_connect_rooms_makes_them_reachable(horizontal_first):
    lv = Level(30, 20)
    a, b = Room(2, 2, 4, 4), Room(20, 12, 5, 5)
    carve_room(lv, a)
    carve_room(lv, b)
    assert not reachable(lv, a.center, b.center)
    connect_rooms(lv, a, b, horizontal_first)
    assert reachable(lv, a.center, b.center)
