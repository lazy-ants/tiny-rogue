from helpers import arena_game
from tiny_rogue import ai
from tiny_rogue.monsters import create_monster


def hostile(g, key, pos):
    m = create_monster(key, pos)
    m.alerted = True
    g.monsters.append(m)
    return m


def bites_over(key: str, seed: int, turns: int = 60) -> int:
    g = arena_game(seed)
    hostile(g, key, (6, 7))
    g.player.max_hp = g.player.hp = 10_000
    for _ in range(turns):
        g.wait()
    return sum(1 for m in g.messages if "you for" in m)


def test_bats_attack_less_often_than_equally_aggressive_chasers():
    bat = sum(bites_over("bat", s) for s in range(8))
    rat = sum(bites_over("rat", s) for s in range(8))
    assert rat > bat > 0


def test_random_steps_stay_on_legal_free_tiles():
    g = arena_game(3)
    bat = hostile(g, "bat", (10, 7))
    other = hostile(g, "rat", (11, 7))
    for _ in range(100):
        before = bat.pos
        if ai.random_step(g, bat):
            assert g.level.can_step(before, bat.pos)
            assert bat.pos not in (other.pos, g.player.pos)


def test_random_step_in_a_dead_end_does_nothing():
    from tiny_rogue.tiles import Tile

    g = arena_game()
    bat = hostile(g, "bat", (20, 7))
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if (dx, dy) != (0, 0):
                g.level.set((20 + dx, 7 + dy), Tile.WALL)
    assert not ai.random_step(g, bat)
    assert bat.pos == (20, 7)


def test_erratic_movement_is_reproducible_for_a_seed():
    def trail(seed):
        g = arena_game(seed)
        bat = hostile(g, "bat", (15, 7))
        out = []
        for _ in range(15):
            g.wait()
            out.append(bat.pos)
        return out

    assert trail(5) == trail(5)
