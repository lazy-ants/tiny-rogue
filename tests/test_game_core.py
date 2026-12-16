import pytest

from tiny_rogue.game import FOV_RADIUS, Game
from tiny_rogue.tiles import Tile


def open_game(seed=1) -> Game:
    g = Game(seed)
    return g


def free_direction(g: Game):
    for d in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        x, y = g.player.pos[0] + d[0], g.player.pos[1] + d[1]
        if g.level.walkable((x, y)):
            return d
    raise AssertionError("player boxed in")


def test_new_game_starts_on_the_level_start_with_fov():
    g = open_game()
    assert g.player.pos == g.level.start
    assert g.state == "playing" and g.depth == 1 and g.turn == 0
    assert g.level.is_visible(g.player.pos)
    assert g.messages


def test_same_seed_same_world():
    a, b = Game(5), Game(5)
    assert a.level.floor_points() == b.level.floor_points()
    assert a.player.pos == b.player.pos


def test_moving_onto_floor_spends_a_turn_and_updates_fov():
    g = open_game()
    d = free_direction(g)
    before = g.player.pos
    assert g.move_player(*d)
    assert g.player.pos == (before[0] + d[0], before[1] + d[1])
    assert g.turn == 1
    assert g.level.is_visible(g.player.pos)


def test_walking_into_a_wall_costs_nothing():
    g = open_game()
    room = g.level.rooms[0]
    g.player.pos = (room.x, room.y)  # top-left corner of the first room
    assert g.level.get((room.x, room.y - 1)) == Tile.WALL
    assert not g.move_player(0, -1)
    assert g.turn == 0 and g.player.pos == (room.x, room.y)


def test_invalid_steps_raise():
    g = open_game()
    with pytest.raises(ValueError):
        g.move_player(0, 0)
    with pytest.raises(ValueError):
        g.move_player(2, 0)


def test_wait_passes_a_turn_and_game_over_blocks_actions():
    g = open_game()
    assert g.wait() and g.turn == 1
    g.state = "dead"
    assert not g.wait()
    assert not g.move_player(*free_direction(g))
    assert g.over


def test_fov_radius_constant_is_sane():
    assert 4 <= FOV_RADIUS <= 12
