from helpers import arena_game
from tiny_rogue.geometry import chebyshev
from tiny_rogue.monsters import create_monster
from tiny_rogue.tiles import Tile


def imp(g, pos):
    m = create_monster("imp", pos)
    m.alerted = True
    g.monsters.append(m)
    return m


def test_healthy_imp_chases_like_any_other_monster():
    g = arena_game()
    m = imp(g, (12, 7))
    g.wait()
    assert chebyshev(m.pos, g.player.pos) == 6
    assert not m.fleeing


def test_wounded_imp_flees_and_announces_it():
    g = arena_game()
    m = imp(g, (8, 7))
    m.hp = 2  # under 40% of 8
    g.wait()
    assert m.fleeing
    assert any("flees" in msg for msg in g.messages)
    assert chebyshev(m.pos, g.player.pos) > 3


def test_fleeing_imp_regenerates_and_eventually_returns():
    g = arena_game()
    m = imp(g, (25, 7))
    m.hp = 2
    g.player.hp = g.player.max_hp = 10_000
    seen_fleeing = seen_returning = False
    for _ in range(60):
        g.wait()
        if m.fleeing:
            seen_fleeing = True
        elif seen_fleeing:
            seen_returning = True
            break
    assert seen_fleeing and seen_returning
    assert m.hp >= 0.7 * m.max_hp


def test_cornered_imp_fights_back():
    g = arena_game()
    # dead-end pocket: the imp stands in a one-tile alcove next to the player
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            g.level.set((20 + dx, 3 + dy), Tile.WALL)
    g.level.set((20, 3), Tile.FLOOR)
    g.level.set((20, 4), Tile.FLOOR)
    g.player.pos = (20, 4)
    g._refresh_view()
    m = imp(g, (20, 3))
    m.hp = 1
    hp = g.player.hp
    g.wait()
    assert m.fleeing
    assert g.player.hp < hp
