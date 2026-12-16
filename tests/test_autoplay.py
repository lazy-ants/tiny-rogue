from helpers import arena_game
from tiny_rogue import autoplay
from tiny_rogue.game import Game
from tiny_rogue.monsters import create_monster
from tiny_rogue.tiles import Tile


def corridorise(g, x_from=1, x_to=None):
    """Wall off rows 6 and 8 so row 7 becomes the only route east."""
    x_to = x_to if x_to is not None else g.level.width - 2
    for x in range(x_from, x_to + 1):
        g.level.set((x, 6), Tile.WALL)
        g.level.set((x, 8), Tile.WALL)
    g._refresh_view()


def test_frontier_tiles_touch_unexplored_space():
    g = arena_game()
    assert autoplay.is_frontier(g, (13, 7))  # edge of what the player has seen
    assert not autoplay.is_frontier(g, (5, 7))  # fully surrounded by explored tiles
    assert not autoplay.is_frontier(g, (30, 7))  # not explored at all


def test_auto_explore_reveals_the_arena_and_then_reports_nothing_left():
    g = arena_game()
    for _ in range(40):
        if g.auto_explore() == 0:
            break
    assert all(g.level.is_explored(p) for p in g.level.floor_points())
    assert g.auto_explore() == 0
    assert "nothing left to explore" in g.messages[-1]


def test_auto_explore_walks_to_visible_loot_and_stops_after_the_pickup():
    g = arena_game()
    g.items[(9, 7)] = "gold"
    spent = g.auto_explore()
    assert spent == 4 and g.player.pos == (9, 7) and g.player.gold > 0


def test_auto_explore_refuses_with_enemies_in_sight():
    g = arena_game()
    g.monsters.append(create_monster("rat", (10, 7)))
    assert g.auto_explore() == 0
    assert "enemies in sight" in g.messages[-1]
    assert g.turn == 0


def test_auto_explore_stops_when_a_monster_appears():
    g = arena_game(width=60)
    g.monsters.append(create_monster("rat", (30, 7)))
    spent = g.auto_explore()
    assert spent > 0 and g.enemies_in_sight()
    assert "something is in view" in g.messages[-1]


def test_routes_avoid_known_traps_but_not_when_there_is_no_other_way():
    g = arena_game()
    g.traps[(6, 7)] = True
    path = autoplay.path_to(g, (8, 7))
    assert (6, 7) not in path
    corridorise(g, 1, 12)
    corridor = autoplay.path_to(g, (8, 7))
    assert (6, 7) in corridor  # the trap blocks the only route: go through


def test_go_down_travels_to_known_stairs_then_descends():
    g = Game(3)
    g.monsters.clear()
    g.level.reveal_all()
    for _ in range(60):
        if g.depth > 1:
            break
        g.go_down()
    assert g.depth == 2


def test_go_down_without_knowing_the_stairs_explains_why():
    g = arena_game()
    assert g.go_down() == 0
    assert "haven't found the stairs" in g.messages[-1]


def test_go_down_on_the_stairs_descends_immediately():
    g = Game(5)
    g.player.pos = g.level.stairs_down
    assert g.go_down() == 1 and g.depth == 2


def test_travel_stops_for_hazards_like_pickups():
    g = arena_game(width=40)
    corridorise(g)
    g.level.reveal_all()
    g.items[(10, 7)] = "gold"
    g.go_down()
    assert g.player.pos == (10, 7)
