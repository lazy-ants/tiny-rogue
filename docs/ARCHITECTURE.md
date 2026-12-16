# Architecture

tiny-rogue is organised in layers. Dependencies only point downwards, and everything above
`ui.CursesScreen` can be tested without a terminal.

```
cli ──► ui (App, CursesScreen)
          │        └─ keys, theme
          ├──► view ──► score, highscores, look
          └──► game ──► ai, combat, items, monsters, autoplay, pathing
                  └──► dungeon, level, fov, room, tiles, geometry
bot, simulate ──► game          (headless, no ui)
```

## Layers

**Geometry and map** — `geometry` (points, Bresenham), `tiles`, `room`, `level` (grid, visibility
and exploration memory), `dungeon` (rooms-and-corridors generator, stairs placement), `fov`
(recursive shadowcasting). Pure functions over a `Level`; the generator takes a `random.Random`.

**Game rules** — `entities`, `combat`, `monsters` / `items` (data tables), `ai` (one function per
behaviour), `pathing` (BFS), `game.Game` (the turn engine). `Game` is the only mutable aggregate
and the only place that advances time. `end_turn` runs, in order: refresh the view, monsters act,
hunger, regeneration, trap sensing, turn counter, death check.

**Presentation** — `view` turns a `Game` into a list of `Draw(y, x, text, style)` commands; it
never imports curses. `theme` maps style names to colours. `keys` maps raw key codes to
`Command`s. `ui.App` is the controller: render, read a key, dispatch. It talks to a `Screen`
protocol, so tests use `FakeScreen` and the real game uses `CursesScreen`.

**Tools** — `autoplay` (auto-explore and stair travel, used by the player and the bot), `bot`
(rule-based autopilot), `simulate` (many bot games, optionally across processes), `highscores`
(JSON file, atomic writes), `config` (CLI parsing, seeds).

## Determinism

All randomness flows from `Game.rng`, seeded once. Monster AI, loot, trap sensing and combat rolls
all use it, in a fixed order, so `(seed, key sequence)` fully determines a run. Simulations rely
on this, and `test_bot_games_are_reproducible` guards it. Do not call the global `random` module.

## Adding a monster

1. Add a `MonsterTemplate` to `MONSTERS` in `monsters.py` (stats, depth range, spawn weight,
   `speed` where 2 means "acts every other turn", `attack_range` for shooters).
2. If it needs new behaviour, write `def my_behaviour(game, monster)` in `ai.py` and register it
   in the behaviour table. Reuse `chase` or `ranged` where you can.
3. Add a unit test in the style of `tests/test_ai_*.py` using `helpers.arena_game()`, an open
   arena with no monsters, so the test controls everything.
4. Run `tiny-rogue --simulate 200` before and after: spawn tables are the main balance lever.

## Adding an item

1. Add an `ItemTemplate` to `ITEMS` in `items.py`.
2. Potions and scrolls get their effect in `Game.use_item`; weapons, armour and food work through
   their kind and `value` already.
3. Add a test next to `test_potions.py` / `test_scrolls.py` / `test_equipment.py`.
4. If the autopilot should use it, teach `Bot._maintain` or `Bot._fight`.

## Testing approach

- Rules are tested through `Game` on an empty arena (`tests/helpers.py`), not through mocks.
- `view` and `look` are tested as data: assert on the `Draw` lists and strings.
- `ui` is tested with a scripted `FakeScreen`; `tests/test_e2e.py` also plays whole sessions with a
  keyboard-driven scripted player and runs the real curses program in a pseudo-terminal.
- `tests/test_balance.py` runs batches of bot games and checks loose bounds on win rate and depth.

## Known limits

- Terminal size is fixed at a minimum of 80x24; the map is a fixed 60x20.
- The bot is a yardstick, not a strong player, so balance conclusions are only as good as it is.
- Windows needs `windows-curses`; the pty smoke test is skipped there.
