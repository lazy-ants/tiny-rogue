from tiny_rogue.dungeon import carve_room
from tiny_rogue.fov import compute_fov
from tiny_rogue.level import Level
from tiny_rogue.room import Room
from tiny_rogue.tiles import Tile


def open_room(w=21, h=15) -> Level:
    lv = Level(w + 2, h + 2)
    carve_room(lv, Room(1, 1, w, h))
    return lv


def test_origin_always_visible_even_with_zero_radius():
    lv = open_room()
    assert compute_fov(lv, (5, 5), 0) == {(5, 5)}


def test_open_room_everything_in_radius_is_visible():
    lv = open_room()
    vis = compute_fov(lv, (10, 7), 5)
    for dx in range(-5, 6):
        for dy in range(-5, 6):
            if dx * dx + dy * dy <= 25:
                assert (10 + dx, 7 + dy) in vis


def test_nothing_beyond_radius_is_visible():
    lv = open_room()
    vis = compute_fov(lv, (10, 7), 4)
    assert all((x - 10) ** 2 + (y - 7) ** 2 <= 16 for x, y in vis)


def test_pillar_casts_a_shadow_but_is_itself_seen():
    lv = open_room()
    lv.set((8, 7), Tile.WALL)
    vis = compute_fov(lv, (5, 7), 10)
    assert (8, 7) in vis  # the pillar face is lit
    assert (9, 7) not in vis and (10, 7) not in vis  # directly behind it
    assert (8, 5) in vis  # sideways is still visible


def test_walls_enclose_the_lit_area():
    lv = open_room(6, 4)
    vis = compute_fov(lv, (3, 2), 12)
    floor = set(lv.floor_points())
    assert floor <= vis
    assert (0, 0) in vis and (7, 5) in vis  # corner walls seen from inside


def test_cannot_see_into_a_closed_room():
    lv = Level(30, 12)
    carve_room(lv, Room(1, 1, 5, 5))
    carve_room(lv, Room(15, 1, 5, 5))
    vis = compute_fov(lv, (3, 3), 20)
    assert not any(lv.walkable(p) and p[0] >= 15 for p in vis)


def test_sight_through_a_doorway():
    lv = Level(30, 12)
    carve_room(lv, Room(1, 3, 5, 5))
    carve_room(lv, Room(15, 3, 5, 5))
    for x in range(6, 15):
        lv.set((x, 5), Tile.FLOOR)
    vis = compute_fov(lv, (3, 5), 20)
    assert (10, 5) in vis and (17, 5) in vis
    assert (17, 3) not in vis  # off-axis tiles in the far room are hidden by the corridor walls
