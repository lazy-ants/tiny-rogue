"""Pure rendering: turn game state into draw commands. No curses in here.

Layout for the minimum 80x24 terminal::

    rows 0-19   map (60 columns)  | sidebar (columns 61-79)
    rows 20-22  message log
    row  23     key hints
"""

from __future__ import annotations

from dataclasses import dataclass

from . import items
from .entities import INVENTORY_SIZE
from .game import Game
from .geometry import Point
from .highscores import ScoreEntry
from .score import compute_score, score_breakdown
from .tiles import Tile, glyph

MIN_COLS = 80
MIN_ROWS = 24
MAP_ROWS = 20
MAP_COLS = 60
SIDEBAR_X = MAP_COLS + 1
SIDEBAR_WIDTH = MIN_COLS - SIDEBAR_X
LOG_LINES = 3
HINTS = "move:hjklyubn .wait r:rest >:stairs i:pack d:drop x:auto ;:look ?:help q:quit"


@dataclass(frozen=True)
class Draw:
    """Write ``text`` at row ``y``, column ``x`` using a named style."""

    y: int
    x: int
    text: str
    style: str = "plain"


def tile_cell(game: Game, pos: Point) -> tuple[str, str] | None:
    """Glyph and style for one map tile, or ``None`` if the player knows nothing about it."""
    level = game.level
    if not level.is_explored(pos):
        return None
    if not level.is_visible(pos):
        tile = level.get(pos)
        if tile == Tile.WALL:
            return glyph(tile), "wall_dim"
        if tile == Tile.STAIRS_DOWN:
            return glyph(tile), "stairs_dim"
        return glyph(tile), "floor_dim"

    if pos == game.player.pos:
        return game.player.glyph, "player"
    monster = game.monster_at(pos)
    if monster is not None:
        return monster.glyph, "boss" if monster.behaviour == "boss" else "monster"
    key = game.items.get(pos)
    if key is not None:
        return items.get(key).glyph, "gold" if key == "gold" else "item"
    if game.traps.get(pos):
        return "^", "trap"
    tile = level.get(pos)
    if tile == Tile.WALL:
        return glyph(tile), "wall"
    return glyph(tile), "stairs" if tile == Tile.STAIRS_DOWN else "floor"


def map_rows(game: Game) -> list[list[tuple[str, str]]]:
    """Every map row as ``(glyph, style)`` cells; unknown tiles are blank."""
    level = game.level
    return [
        [tile_cell(game, (x, y)) or (" ", "plain") for x in range(level.width)]
        for y in range(level.height)
    ]


def _runs(cells: list[tuple[str, str]]) -> list[tuple[int, str, str]]:
    """Collapse neighbouring cells with the same style into ``(start, text, style)`` runs."""
    runs: list[tuple[int, str, str]] = []
    for x, (ch, style) in enumerate(cells):
        if runs and runs[-1][2] == style and runs[-1][0] + len(runs[-1][1]) == x:
            start, text, _ = runs[-1]
            runs[-1] = (start, text + ch, style)
        else:
            runs.append((x, ch, style))
    return runs


def map_draws(game: Game) -> list[Draw]:
    draws = []
    for y, row in enumerate(map_rows(game)):
        for x, text, style in _runs(row):
            if text.strip() or style != "plain":
                draws.append(Draw(y, x, text, style))
    return draws


def fit(text: str, width: int) -> str:
    return text if len(text) <= width else text[: max(0, width - 1)] + "…"


def bar(value: int, maximum: int, width: int = 10) -> str:
    filled = 0 if maximum <= 0 else round(width * max(0, min(value, maximum)) / maximum)
    return "#" * filled + "-" * (width - filled)


def _hp_style(hp: int, max_hp: int) -> str:
    if hp * 10 <= max_hp * 3:
        return "hud_danger"
    return "hud_warn" if hp * 10 <= max_hp * 6 else "hud_good"


def sidebar_draws(game: Game) -> list[Draw]:
    p = game.player
    w = SIDEBAR_WIDTH
    weapon = items.get(p.weapon).name if p.weapon else "fists"
    armor = items.get(p.armor).name if p.armor else "none"
    hunger_style = {"Fed": "hud", "Hungry": "hud_warn"}.get(p.hunger, "hud_danger")
    lines: list[tuple[str, str]] = [
        ("TINY ROGUE", "title"),
        (f"Depth {game.depth}/{game.max_depth}", "hud"),
        ("", "hud"),
        (f"HP {p.hp}/{p.max_hp}", _hp_style(p.hp, p.max_hp)),
        (f"[{bar(p.hp, p.max_hp)}]", _hp_style(p.hp, p.max_hp)),
        (f"Lv {p.level} XP {p.xp}/{p.xp_to_next}", "hud"),
        (f"Pow {p.attack_power}  Def {p.armor_value}", "hud"),
        (p.hunger, hunger_style),
        (f"Gold {p.gold} Kills {p.kills}", "hud"),
        (f"Turn {game.turn}", "hud_dim"),
        ("", "hud"),
        (f"Wpn {weapon}", "hud"),
        (f"Arm {armor}", "hud"),
        ("", "hud"),
    ]
    nearby = game.enemies_in_sight()[:5]
    if nearby:
        lines.append(("In sight:", "hud_dim"))
        for m in nearby:
            lines.append((f"{m.glyph} {m.name} {m.hp}/{m.max_hp}", "monster"))
    return [
        Draw(y, SIDEBAR_X, fit(text, w), style) for y, (text, style) in enumerate(lines) if text
    ]


def log_draws(game: Game, cols: int = MIN_COLS) -> list[Draw]:
    recent = game.messages[-LOG_LINES:]
    draws = []
    for i, text in enumerate(recent):
        newest = i == len(recent) - 1
        draws.append(Draw(MAP_ROWS + i, 0, fit(text, cols - 1), "log_new" if newest else "log"))
    return draws


def too_small_frame(cols: int, rows: int) -> list[Draw]:
    msg = f"Terminal too small: {cols}x{rows}, need {MIN_COLS}x{MIN_ROWS}"
    return [Draw(0, 0, fit(msg, max(1, cols - 1)), "hud_danger")]


def build_frame(game: Game, cols: int = MIN_COLS, rows: int = MIN_ROWS) -> list[Draw]:
    if cols < MIN_COLS or rows < MIN_ROWS:
        return too_small_frame(cols, rows)
    return [
        *map_draws(game),
        *sidebar_draws(game),
        *log_draws(game, cols),
        Draw(MIN_ROWS - 1, 0, fit(HINTS, cols - 1), "hud_dim"),
    ]


# -- overlays --------------------------------------------------------------------------------
OVERLAY_X = 2
OVERLAY_Y = 1
OVERLAY_WIDTH = MAP_COLS - 4


def _panel(lines: list[tuple[str, str]], height: int | None = None) -> list[Draw]:
    """A blank, bordered-by-whitespace panel over the map with the given ``(text, style)`` lines."""
    height = height or len(lines) + 2
    draws = [Draw(OVERLAY_Y + i, OVERLAY_X, " " * OVERLAY_WIDTH, "overlay") for i in range(height)]
    for i, (text, style) in enumerate(lines):
        draws.append(Draw(OVERLAY_Y + 1 + i, OVERLAY_X + 1, fit(text, OVERLAY_WIDTH - 2), style))
    return draws


def inventory_frame(game: Game, dropping: bool = False) -> list[Draw]:
    p = game.player
    title = (
        "Drop which item?  (letter: drop,  Esc: cancel)"
        if dropping
        else "Inventory  (letter: use / equip,  Esc: close)"
    )
    lines: list[tuple[str, str]] = [(title, "overlay_title")]
    if not p.inventory:
        lines.append(("Your pack is empty.", "overlay_dim"))
    for i, key in enumerate(p.inventory):
        t = items.get(key)
        lines.append((f"{chr(ord('a') + i)}) {t.name:<20} {t.blurb}", "overlay"))
    lines.append(("", "overlay"))
    weapon = items.get(p.weapon) if p.weapon else None
    armor = items.get(p.armor) if p.armor else None
    lines.append(
        (f"Wielding: {weapon.name + f' (+{weapon.value})' if weapon else 'nothing'}", "overlay")
    )
    lines.append(
        (f"Wearing:  {armor.name + f' (+{armor.value})' if armor else 'nothing'}", "overlay")
    )
    lines.append((f"Pack: {len(p.inventory)}/{INVENTORY_SIZE}", "overlay_dim"))
    return _panel(lines)


def format_scores(entries: list[ScoreEntry]) -> str:
    """Plain-text high score table (also used for ``--scores``)."""
    if not entries:
        return "No scores yet. Go and die gloriously."
    rows = ["  #  score  depth  lvl  outcome                      date"]
    for i, e in enumerate(entries, 1):
        rows.append(f"{i:>3} {e.score:>6} {e.depth:>6} {e.level:>4}  {e.outcome:<27}  {e.day}")
    return "\n".join(rows)


def end_frame(
    game: Game, rank: int | None, table: list[ScoreEntry], saved: bool = True
) -> list[Draw]:
    won = game.state == "won"
    lines: list[tuple[str, str]] = [
        ("*** VICTORY ***" if won else "*** YOU DIED ***", "title" if won else "hud_danger"),
        (
            "The dragon is slain and the dungeon is yours."
            if won
            else f"Killed by {game.killed_by or 'unknown causes'} on depth {game.depth}.",
            "overlay",
        ),
        ("", "overlay"),
    ]
    for label, points in score_breakdown(game):
        lines.append((f"{label:<24}{points:>8}", "overlay"))
    lines.append((f"{'TOTAL':<24}{compute_score(game):>8}", "overlay_title"))
    lines.append(("", "overlay"))
    if not saved:
        lines.append(("This score could not be saved.", "hud_danger"))
    elif rank is None:
        lines.append(("Not good enough for the top ten this time.", "overlay_dim"))
    else:
        lines.append((f"New high score! You are number {rank} of the top ten.", "overlay_title"))
    lines.append(("", "overlay"))
    for i, e in enumerate(table[:3], 1):
        mark = ">" if rank == i else " "
        lines.append(
            (f"{mark}{i}. {e.score:>6}  {e.outcome}", "overlay_title" if rank == i else "overlay")
        )
    lines.append(("", "overlay"))
    lines.append(("Press any key.", "overlay_dim"))
    return _panel(lines)


HELP_LINES = [
    ("Controls", "overlay_title"),
    ("move        hjkl yubn, arrows or the numeric keypad", "overlay"),
    ("            (bump into a monster to attack it)", "overlay"),
    (".  s  5     wait a turn         r   rest until healed", "overlay"),
    (">           take the stairs (or travel to them)", "overlay"),
    ("x           auto-explore        ;   list what you see", "overlay"),
    ("i           inventory           d   drop an item", "overlay"),
    ("q           quit (asks first)", "overlay"),
    ("", "overlay"),
    ("Symbols", "overlay_title"),
    ("@ you      > stairs   ^ trap   $ gold", "overlay"),
    ("! potion   ? scroll   / weapon   [ armor   % food", "overlay"),
    ("letters are monsters", "overlay"),
    ("", "overlay"),
    ("Keep an eye on hunger: eat rations before you starve.", "overlay_dim"),
    ("Press any key to close.", "overlay_dim"),
]


def help_frame() -> list[Draw]:
    return _panel(list(HELP_LINES))


def look_frame(lines: list[str]) -> list[Draw]:
    body = [(text, "overlay") for text in lines] or [
        ("You see nothing of interest.", "overlay_dim")
    ]
    return _panel(
        [("You see:", "overlay_title"), *body, ("", "overlay"), ("Press any key.", "overlay_dim")]
    )
