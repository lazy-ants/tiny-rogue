from helpers import arena_game
from tiny_rogue.geometry import manhattan
from tiny_rogue.monsters import create_monster


def read(g, key):
    g.player.inventory.append(key)
    return g.use_item(len(g.player.inventory) - 1)


def test_teleport_moves_the_player_far_away_to_a_free_tile():
    g = arena_game()
    start = g.player.pos
    blocker = create_monster("rat", (30, 7))
    g.monsters.append(blocker)
    assert read(g, "scroll_teleport")
    assert manhattan(start, g.player.pos) >= 10
    assert g.player.pos != blocker.pos
    assert g.level.walkable(g.player.pos)
    assert not g.player.inventory


def test_teleport_refreshes_the_view_and_can_pick_up_loot():
    g = arena_game(2, width=24, height=8)
    for p in list(g.level.floor_points()):
        if manhattan(p, g.player.pos) >= 10:
            g.items[p] = "gold"
    read(g, "scroll_teleport")
    assert g.level.is_visible(g.player.pos)
    assert g.player.gold > 0


def test_mapping_explores_the_whole_floor():
    g = arena_game()
    assert not g.level.is_explored((30, 3))
    read(g, "scroll_mapping")
    assert all(g.level.is_explored(p) for p in g.level.floor_points())


def test_fire_hurts_everything_in_sight_and_nothing_outside():
    g = arena_game()
    near = create_monster("goblin", (9, 7))
    weak = create_monster("rat", (8, 7))
    far = create_monster("goblin", (36, 12))
    g.monsters.extend([near, weak, far])
    near_hp, far_hp = near.hp, far.hp
    read(g, "scroll_fire")
    assert near.hp == near_hp - 12 or near not in g.monsters
    assert weak not in g.monsters and g.player.kills >= 1
    assert far.hp == far_hp
    assert any("ash" in m for m in g.messages)


def test_fire_with_no_targets_is_harmless_but_consumed():
    g = arena_game()
    assert read(g, "scroll_fire")
    assert not g.player.inventory
    assert any("harmlessly" in m for m in g.messages)


def test_fire_wakes_monsters_that_survive():
    g = arena_game()
    ogre = create_monster("ogre", (9, 7))
    g.monsters.append(ogre)
    read(g, "scroll_fire")
    assert ogre.alive and ogre.alerted
