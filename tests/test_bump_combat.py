from tiny_rogue.game import Game
from tiny_rogue.monsters import create_monster


def place_next_to_player(g: Game, key: str):
    g.monsters.clear()
    for d in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        pos = (g.player.pos[0] + d[0], g.player.pos[1] + d[1])
        if g.level.walkable(pos):
            m = create_monster(key, pos)
            g.monsters.append(m)
            return m, d
    raise AssertionError("no free neighbour")


def test_moving_into_a_monster_attacks_instead_of_moving():
    g = Game(1)
    m, d = place_next_to_player(g, "goblin")
    start = g.player.pos
    assert g.move_player(*d)
    assert g.player.pos == start
    assert m.hp < m.max_hp
    assert g.turn == 1
    assert any("goblin" in msg for msg in g.messages)


def test_killing_a_monster_removes_it_and_counts_the_kill():
    g = Game(2)
    m, d = place_next_to_player(g, "rat")
    m.hp = 1
    g.move_player(*d)
    assert m not in g.monsters
    assert g.player.kills == 1
    assert "kill" in g.messages[-1]
    assert g.monster_at(m.pos) is None


def test_attacking_alerts_the_target():
    g = Game(3)
    m, d = place_next_to_player(g, "ogre")
    g.move_player(*d)
    assert m.alerted


def test_damage_player_records_the_first_killer_and_ends_the_game():
    g = Game(4)
    assert g.damage_player(5, "a rat") == 5 and g.player.alive
    g.damage_player(999, "an ogre")
    g.damage_player(5, "a troll")
    assert g.killed_by == "an ogre"
    g.end_turn()
    assert g.state == "dead" and g.over
    assert "ogre" in g.messages[-1]
    assert not g.wait()


def test_no_actions_after_death_even_attacks():
    g = Game(5)
    m, d = place_next_to_player(g, "rat")
    g.state = "dead"
    assert not g.move_player(*d)
    assert m.hp == m.max_hp
