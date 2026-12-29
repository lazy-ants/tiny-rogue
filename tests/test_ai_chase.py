from helpers import arena_game
from tiny_rogue.geometry import chebyshev
from tiny_rogue.monsters import create_monster


def spawn(g, key, pos, alerted=True):
    m = create_monster(key, pos)
    m.alerted = alerted
    g.monsters.append(m)
    return m


def test_adjacent_monster_attacks_the_player_each_turn():
    g = arena_game()
    spawn(g, "goblin", (6, 7))
    hp = g.player.hp
    g.wait()
    assert g.player.hp < hp
    assert any("goblin" in m and "you" in m for m in g.messages)


def test_alerted_monster_closes_the_distance_one_step_per_turn():
    g = arena_game()
    m = spawn(g, "rat", (12, 7))
    dists = []
    for _ in range(3):
        dists.append(chebyshev(m.pos, g.player.pos))
        g.wait()
    assert dists == [7, 6, 5]


def test_monster_that_has_not_noticed_the_player_stays_put():
    g = arena_game()
    far = spawn(g, "rat", (36, 12), alerted=False)  # well outside the 8-tile sight radius
    assert not g.level.is_visible(far.pos)
    pos = far.pos
    g.wait()
    assert far.pos == pos and not far.alerted


def test_seeing_the_monster_wakes_it_up():
    g = arena_game()
    m = spawn(g, "rat", (10, 7), alerted=False)
    g.wait()
    assert m.alerted


def test_slow_monsters_act_every_other_turn():
    g = arena_game()
    ogre = spawn(g, "ogre", (20, 7))
    positions = []
    for _ in range(4):
        g.wait()
        positions.append(ogre.pos)
    moved = sum(1 for a, b in zip(positions, positions[1:], strict=False) if a != b)
    assert moved <= 2
    assert chebyshev(ogre.pos, (20, 7)) <= 2


def test_monsters_do_not_stack_or_walk_through_each_other():
    g = arena_game()
    a = spawn(g, "rat", (8, 7))
    b = spawn(g, "rat", (9, 7))
    for _ in range(6):
        g.wait()
        assert a.pos != b.pos
        assert g.player.pos not in (a.pos, b.pos)


def test_monster_walks_around_walls_to_reach_the_player():
    from tiny_rogue.tiles import Tile

    g = arena_game()
    for y in range(1, 12):
        g.level.set((10, y), Tile.WALL)  # wall with a gap at the bottom
    spawn(g, "rat", (14, 3))
    for _ in range(40):
        g.wait()
        if g.player.hp < g.player.max_hp:
            break
    assert g.player.hp < g.player.max_hp  # it reached and bit the player


def test_a_killing_blow_ends_the_game_and_stops_further_monster_actions():
    g = arena_game()
    spawn(g, "troll", (6, 7))
    spawn(g, "troll", (6, 8))
    g.player.hp = 1
    g.wait()
    assert g.state == "dead" and g.killed_by == "a troll"
    n = len(g.messages)
    g.wait()
    assert len(g.messages) == n


def test_nobody_attacks_a_player_who_is_already_dead():
    g = arena_game()
    g.player.hp = 1
    for pos in ((4, 7), (6, 7), (5, 6)):
        spawn(g, "goblin", pos)
    g.wait()
    assert g.state == "dead"
    assert sum("hits you" in m for m in g.messages) == 1
