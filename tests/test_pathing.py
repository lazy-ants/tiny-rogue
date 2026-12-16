from tiny_rogue.dungeon import carve_room
from tiny_rogue.level import Level
from tiny_rogue.pathing import distance_map, find_path, nearest
from tiny_rogue.room import Room
from tiny_rogue.tiles import Tile


def arena() -> Level:
    lv = Level(20, 10)
    carve_room(lv, Room(1, 1, 18, 8))
    return lv


def test_straight_and_diagonal_paths_are_shortest():
    lv = arena()
    straight = find_path(lv, (2, 2), (6, 2))
    assert len(straight) == 4 and straight[-1] == (6, 2)  # several equally short routes exist
    for a, b in zip([(2, 2), *straight[:-1]], straight, strict=True):
        assert lv.can_step(a, b)
    assert len(find_path(lv, (2, 2), (6, 6))) == 4  # diagonal steps cost one


def test_already_there_is_empty_path_and_unreachable_is_none():
    lv = arena()
    assert find_path(lv, (3, 3), (3, 3)) == []
    lv.set((10, 4), Tile.WALL)
    assert find_path(lv, (3, 3), (10, 4)) is None


def test_path_goes_around_a_wall():
    lv = arena()
    for y in range(1, 8):
        lv.set((8, y), Tile.WALL)  # gap only at y=8
    path = find_path(lv, (4, 2), (12, 2))
    assert path is not None and path[-1] == (12, 2)
    assert (8, 8) in path or any(p[1] == 8 for p in path)
    assert all(lv.walkable(p) for p in path)


def test_blocked_tiles_are_avoided_but_blocked_goal_is_reachable():
    lv = arena()
    blocked = {(4, 2), (4, 1), (4, 3)}
    path = find_path(lv, (3, 2), (5, 2), blocked)
    assert path is not None and not (set(path) & blocked)
    onto_blocked = find_path(lv, (3, 2), (5, 2), {(5, 2)})
    assert onto_blocked is not None and onto_blocked[-1] == (5, 2)


def test_distance_map_with_limit():
    lv = arena()
    full = distance_map(lv, (2, 2))
    assert full[(2, 2)] == 0 and full[(18, 8)] == 16
    near = distance_map(lv, (2, 2), max_dist=2)
    assert max(near.values()) == 2
    assert (2, 5) not in near


def test_nearest_finds_closest_match():
    lv = arena()
    targets = {(10, 2), (15, 8)}
    path = nearest(lv, (8, 2), lambda p: p in targets)
    assert path is not None and path[-1] == (10, 2)
    assert nearest(lv, (8, 2), lambda p: False) is None
