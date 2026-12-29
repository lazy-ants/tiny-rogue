from helpers import arena_game
from tiny_rogue.fov import has_line_of_sight
from tiny_rogue.monsters import create_monster
from tiny_rogue.tiles import Tile


def archer(g, pos):
    m = create_monster("archer", pos)
    m.alerted = True
    g.monsters.append(m)
    return m


def test_line_of_sight_is_blocked_by_walls_but_not_by_endpoints():
    g = arena_game()
    assert has_line_of_sight(g.level, (3, 3), (10, 3))
    g.level.set((6, 3), Tile.WALL)
    assert not has_line_of_sight(g.level, (3, 3), (10, 3))
    assert has_line_of_sight(g.level, (3, 3), (5, 3))
    g.level.set((10, 3), Tile.WALL)  # an opaque target tile does not block its own line
    assert has_line_of_sight(g.level, (7, 3), (10, 3))


def test_archer_shoots_from_range_without_approaching():
    g = arena_game()
    a = archer(g, (10, 7))  # 5 tiles away, inside range 6
    hp = g.player.hp
    g.wait()
    assert a.pos == (10, 7)
    assert g.player.hp < hp
    assert any("shoots you" in m for m in g.messages)


def test_archer_out_of_range_walks_closer():
    g = arena_game()
    a = archer(g, (20, 7))  # 15 tiles away
    g.wait()
    assert a.pos[0] < 20
    assert not any("shoots" in m for m in g.messages)


def test_archer_cannot_shoot_through_walls():
    g = arena_game()
    for y in range(4, 11):
        g.level.set((8, y), Tile.WALL)
    a = archer(g, (11, 7))
    hp = g.player.hp
    g.wait()
    assert g.player.hp == hp
    assert not any("shoots" in m for m in g.messages)
    assert a.alerted


def test_archer_uses_melee_when_adjacent():
    g = arena_game()
    archer(g, (6, 7))
    g.wait()
    assert any("hits you" in m for m in g.messages)
    assert not any("shoots" in m for m in g.messages)


def test_nobody_shoots_from_outside_the_players_view():
    for key in ("archer", "dragon"):
        g = arena_game()
        m = create_monster(key, (11, 13))  # 6 tiles off on both axes: in range, out of view
        m.alerted = True
        g.monsters.append(m)
        assert not g.level.is_visible(m.pos)
        hp = g.player.hp
        g.wait()
        assert g.player.hp == hp, key
        assert m.pos != (11, 13), "it walks closer instead"
