from helpers import arena_game
from tiny_rogue import ai
from tiny_rogue.game import Game
from tiny_rogue.monsters import create_monster
from tiny_rogue.tiles import Tile


def dragons(g):
    return [m for m in g.monsters if m.key == "dragon"]


def test_the_final_floor_has_a_dragon_where_the_stairs_would_be():
    g = Game(3, max_depth=1)
    assert len(dragons(g)) == 1
    assert g.level.stairs_down is None
    lair = dragons(g)[0].pos
    assert g.level.get(lair) == Tile.FLOOR
    assert not g.level.rooms[0].contains(lair)


def test_earlier_floors_have_stairs_and_no_dragon():
    g = Game(3)
    assert not dragons(g) and g.level.stairs_down is not None


def test_dragon_only_appears_after_descending_to_the_last_floor():
    g = Game(4, max_depth=2)
    g.player.pos = g.level.stairs_down
    g.descend()
    assert len(dragons(g)) == 1
    assert any("shadow" in m for m in g.messages)


def breathe_setup():
    g = arena_game()
    d = create_monster("dragon", (11, 7))
    d.alerted = True
    g.monsters.append(d)
    g.player.max_hp = g.player.hp = 10_000
    return g, d


def test_dragon_breathes_fire_from_range_then_waits_for_the_cooldown():
    g, d = breathe_setup()
    g.wait()
    assert sum("scorches" in m for m in g.messages) == 1
    assert d.cooldown == ai.BREATH_COOLDOWN
    for _ in range(ai.BREATH_COOLDOWN - 1):
        g.wait()
    assert sum("scorches" in m for m in g.messages) == 1  # still cooling down, walking closer
    assert d.pos[0] < 11


def test_dragon_claws_when_adjacent_and_cannot_breathe_through_walls():
    g, d = breathe_setup()
    for y in range(4, 11):
        g.level.set((8, y), Tile.WALL)
    g.wait()
    assert not any("scorches" in m for m in g.messages)
    d.pos = (6, 7)
    g.level.set((8, 7), Tile.FLOOR)
    g.wait()
    assert any("hits you" in m for m in g.messages)


def test_killing_the_dragon_wins_the_game():
    g, d = breathe_setup()
    d.hp = 1
    g.move_player(1, 0)  # not adjacent yet: just walk
    d.pos = (g.player.pos[0] + 1, g.player.pos[1])
    g.move_player(1, 0)
    assert g.state == "won" and g.over
    assert "conquered" in g.messages[-1]
    assert not g.wait() and not g.move_player(1, 0)
