import random

import pytest

from tiny_rogue.dungeon import MAP_HEIGHT, MAP_WIDTH, generate_level
from tiny_rogue.level import Level


def flood(level: Level, start):
    seen, stack = {start}, [start]
    while stack:
        cur = stack.pop()
        for n in level.neighbours4(cur):
            if n not in seen:
                seen.add(n)
                stack.append(n)
    return seen


def test_same_seed_gives_identical_level():
    a = generate_level(random.Random(42))
    b = generate_level(random.Random(42))
    assert a.floor_points() == b.floor_points()
    assert a.rooms == b.rooms


def test_different_seeds_differ():
    a = generate_level(random.Random(1))
    b = generate_level(random.Random(2))
    assert a.floor_points() != b.floor_points()


@pytest.mark.parametrize("seed", range(40))
def test_rooms_fit_do_not_overlap_and_are_all_connected(seed):
    lv = generate_level(random.Random(seed))
    assert (lv.width, lv.height) == (MAP_WIDTH, MAP_HEIGHT)
    assert len(lv.rooms) >= 4
    for i, a in enumerate(lv.rooms):
        for b in lv.rooms[i + 1 :]:
            assert not a.intersects(b, margin=1)
        assert a.x >= 1 and a.y >= 1
        assert a.x + a.w <= lv.width - 1 and a.y + a.h <= lv.height - 1
    reachable = flood(lv, lv.rooms[0].center)
    assert all(r.center in reachable for r in lv.rooms)
    assert set(lv.floor_points()) == reachable  # no stray disconnected pockets


def test_outer_border_stays_wall():
    lv = generate_level(random.Random(7))
    for x in range(lv.width):
        assert not lv.walkable((x, 0)) and not lv.walkable((x, lv.height - 1))
    for y in range(lv.height):
        assert not lv.walkable((0, y)) and not lv.walkable((lv.width - 1, y))
