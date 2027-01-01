import curses

import pytest

from fake_screen import FakeScreen, OutOfKeys
from helpers import arena_game
from tiny_rogue.entities import INVENTORY_SIZE
from tiny_rogue.highscores import HighScores
from tiny_rogue.keys import ESCAPE
from tiny_rogue.monsters import create_monster
from tiny_rogue.ui import QUIT_PROMPT, App


def make(keys, tmp_path, game=None, **kw):
    screen = FakeScreen(keys, **kw)
    app = App(game or arena_game(), screen, HighScores(tmp_path / "s.json"))
    return app, screen


def play_until_out_of_keys(app):
    with pytest.raises(OutOfKeys):
        app.run()


def test_movement_keys_move_the_player(tmp_path):
    app, _ = make("lljk", tmp_path)
    play_until_out_of_keys(app)
    assert app.game.player.pos == (7, 7)  # two right, one down, one up


def test_every_key_press_redraws_the_screen(tmp_path):
    app, screen = make("l.", tmp_path)
    play_until_out_of_keys(app)
    assert len(screen.frames) == 3  # initial + after each of two commands
    assert "Welcome, adventurer" in screen.last_text or "TINY ROGUE" in screen.last_text


def test_unbound_keys_do_nothing(tmp_path):
    app, _ = make("zzQ", tmp_path)
    play_until_out_of_keys(app)
    assert app.game.turn == 0


def test_wait_and_rest_spend_turns(tmp_path):
    g = arena_game()
    g.player.hp = g.player.max_hp - 1
    app, _ = make("..r", tmp_path, g)
    play_until_out_of_keys(app)
    assert g.turn >= 3 and g.player.hp == g.player.max_hp


def test_quit_needs_confirmation(tmp_path):
    app, screen = make("qn.", tmp_path)
    play_until_out_of_keys(app)
    assert QUIT_PROMPT in " ".join(g.text for f in screen.frames for g in f)
    assert app.game.turn == 1  # 'n' declined, play went on

    app, _ = make("qy", tmp_path)
    assert app.run() is False


def test_quitting_does_not_record_a_score(tmp_path):
    app, _ = make("qy", tmp_path)
    app.run()
    assert HighScores(tmp_path / "s.json").load() == []


def test_help_overlay_shows_until_a_key_is_pressed(tmp_path):
    app, screen = make("?..", tmp_path)
    play_until_out_of_keys(app)
    assert any("Controls" in " ".join(d.text for d in f) for f in screen.frames)
    assert "Controls" not in screen.last_text
    assert app.game.turn == 1  # the key that closes help is consumed; only the second '.' waits


def test_inventory_use_by_letter(tmp_path):
    g = arena_game()
    g.player.hp = 5
    g.player.inventory.append("potion_heal")
    app, screen = make("ia", tmp_path, g)
    play_until_out_of_keys(app)
    assert g.player.hp == 17 and not g.player.inventory
    assert any("Inventory" in " ".join(d.text for d in f) for f in screen.frames)


def test_inventory_escape_and_bad_letters(tmp_path):
    g = arena_game()
    g.player.inventory.append("potion_heal")
    app, _ = make(["i", ESCAPE, "i", "z"], tmp_path, g)
    play_until_out_of_keys(app)
    assert g.player.inventory == ["potion_heal"]
    assert g.turn == 0


def test_using_an_empty_slot_reports_it(tmp_path):
    app, _ = make("ic", tmp_path)
    play_until_out_of_keys(app)
    assert "You have nothing in that slot." in app.game.messages


def test_death_records_the_score_and_shows_the_end_screen(tmp_path):
    g = arena_game()
    g.player.hp = 1
    rat = create_monster("rat", (6, 7))
    rat.alerted = True
    g.monsters.append(rat)
    app, screen = make(".....x", tmp_path, g)
    assert app.run() is True  # the loop ends by itself when the player dies
    assert g.state == "dead"
    assert "YOU DIED" in " ".join(d.text for f in screen.frames for d in f)
    table = HighScores(tmp_path / "s.json").load()
    assert len(table) == 1 and table[0].outcome == "Killed by a rat"


def test_small_terminal_shows_a_resize_hint_and_keeps_working(tmp_path):
    app, screen = make("l?", tmp_path, rows=20, cols=60)
    play_until_out_of_keys(app)
    assert "too small" in screen.last_text
    assert app.game.player.pos == (6, 7)


def test_unwritable_score_file_does_not_crash_the_end_screen(tmp_path):
    g = arena_game()
    g.state, g.killed_by = "dead", "a rat"
    screen = FakeScreen("x")
    blocker = tmp_path / "file"
    blocker.write_text("x")
    App(g, screen, HighScores(blocker / "s.json")).run()
    shown = " ".join(d.text for f in screen.frames for d in f)
    assert "YOU DIED" in shown
    assert "could not be saved" in shown and "Not good enough" not in shown


@pytest.mark.parametrize("command", ["i", "d"])
def test_every_slot_of_a_full_pack_can_be_chosen(tmp_path, command):
    for slot in range(INVENTORY_SIZE):
        g = arena_game()
        g.player.inventory = ["ration"] * INVENTORY_SIZE
        g.player.inventory[slot] = "scroll_mapping"
        app, _ = make([command, chr(ord("a") + slot)], tmp_path, g)
        play_until_out_of_keys(app)
        assert "scroll_mapping" not in g.player.inventory, f"slot {slot}"


def test_i_closes_the_pack_while_it_is_not_the_letter_of_an_item(tmp_path):
    g = arena_game()
    g.player.inventory = ["ration"] * 8
    app, _ = make("ii", tmp_path, g)
    play_until_out_of_keys(app)
    assert g.turn == 0 and "You have nothing in that slot." not in g.messages


def test_resizing_the_window_does_not_answer_or_close_anything(tmp_path):
    g = arena_game()
    g.player.inventory = ["scroll_mapping"]
    keys = ["?", curses.KEY_RESIZE, "x", "i", curses.KEY_RESIZE, "a", "q", curses.KEY_RESIZE, "y"]
    app, screen = make(keys, tmp_path, g)
    assert app.run() is False  # every key reached the screen it was meant for
    assert g.player.inventory == [] and g.turn == 1
    assert not screen.script


def test_the_end_screen_survives_a_resize(tmp_path):
    g = arena_game()
    g.state, g.killed_by = "dead", "a rat"
    app, screen = make([curses.KEY_RESIZE, curses.KEY_RESIZE, "x"], tmp_path, g)
    assert app.run() is True
    assert not screen.script and "YOU DIED" in screen.last_text
