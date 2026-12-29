# tiny-rogue

A small terminal roguelike in pure Python (standard library only, no dependencies). Descend eight
procedurally generated floors, manage your hunger and your pack, and slay the dragon that guards
the bottom of the dungeon. A run takes 10–20 minutes. Dying is part of the plan.

<p align="center">
  <img src="docs/demo.gif" alt="A bot exploring a dungeon floor with field of view, sidebar and message log" width="85%">
</p>

<p align="center"><em>Demo: the built-in autoplay bot exploring depth 1.</em></p>

<p align="center">
  <img src="docs/screenshot-dungeon.svg" alt="Depth 4 with field of view, sidebar and message log" width="48%">
  <img src="docs/screenshot-pack.svg" alt="The pack screen overlay" width="48%">
</p>

```
                                                             TINY ROGUE
                                                             Depth 1/8

                                                             HP 30/30
                                                             [##########]
                                                             Lv 1 XP 0/20
                                                             Pow 4  Def 0
                                                             Fed
                                  #       #########          Gold 0 Kills 0
                                  #.      #.......#          Turn 11
                             ######.#######.......#
                            ........@.............#          Wpn fists
                             b....................#          Arm none
                             ..##.....#############
                                #######                      In sight:
                                                             b bat 3/3




You enter the dungeon. Find the stairs down.
Welcome, adventurer. Slay the dragon on depth 8. Press ? for help.
You stop: something is in view!
move:hjklyubn .wait r:rest >:stairs i:pack d:drop x:auto ;:look ?:help q:quit
```

*(a real frame: `tiny-rogue --seed 12`, then `x` to auto-explore until the bat shows up)*

## Install and play

Needs Python 3.10+ and a terminal of at least 80x24 (Linux, macOS; on Windows use WSL or install
`windows-curses`).

```sh
pip install .            # or: pipx install .
tiny-rogue               # a fresh random dungeon
tiny-rogue --seed 42     # a specific, reproducible dungeon
tiny-rogue --daily       # today's dungeon, the same for everyone
tiny-rogue --scores      # the top-ten table
tiny-rogue --scores --json   # the same as JSON (also works with --simulate)
```

Without installing: `PYTHONPATH=src python -m tiny_rogue`.

## Controls

| Key | Action |
| --- | --- |
| `h j k l` `y u b n`, arrows, keypad | move / attack (bump into monsters) |
| `.` `s` `5` | wait a turn |
| `r` | rest until healed (stops when something happens; refused when too hungry to heal) |
| `x` | auto-explore: walk to loot, then the nearest unexplored edge |
| `>` | take the stairs, or travel to them if you have seen them |
| `i` | inventory: press an item's letter to use, drink, read, eat or equip it |
| `d` | drop an item |
| `;` | look: list what is in sight, with bearings |
| `?` | help |
| `q` | quit (asks first) |

Auto-explore and travel always stop when a monster comes into view, you take damage, or something
happens that deserves your attention (a pickup, a trap, hunger).

## What is in the dungeon

- **Nine monsters** with distinct behaviour: rats and kobolds simply charge; bats flutter
  erratically; goblin archers shoot from range and need line of sight; imps run away when hurt
  and come back after healing; ogres hit hard but act every other turn; trolls are just trolls.
  The **ancient dragon** on floor 8 breathes fire from a distance.
- **Items**: healing potions, potions of might and vigor (permanent buffs), scrolls of teleport,
  magic mapping and fire, three weapons, three armours, and food rations. Gold counts towards
  your score.
- **Hunger**: you start with 1000 food and burn 1 per turn. Hungry, weak, then starving, and
  starvation hurts. Food is scarce enough that you cannot rest forever.
- **Hidden spike traps**: you may notice one when you walk next to it. Reading a mapping scroll
  reveals them all.
- **Field of view and fog of war**: recursive shadowcasting. You remember what you have seen but
  not what has moved since.
- **Levelling**: kills grant XP; each level gives +5 max HP (and heals the same), +1 power on
  even levels and +1 defense every third level.
- **Scoring**: depth, kills, level and gold, plus a big bonus for winning. Top ten is saved to
  `~/.local/share/tiny-rogue/scores.json` (override with `TINY_ROGUE_SCORES`).
  A damaged table is kept as `scores.json.corrupt` when the next score is saved.

Everything is deterministic for a given seed and the same sequence of keys, so a bad death can be
replayed and a good run can be shared (with the same version of the game: fixes change the outcome).

## Balance is measured, not guessed

`tiny-rogue --simulate N` plays N headless games with a simple rule-based autopilot (it fights,
drinks potions, eats, equips gear, explores and descends, but has no real tactics) and prints
statistics. The numbers for monsters, loot and food were tuned against 200-game runs so that the
bot wins a bit less than a third of the time while a careful human does considerably better:

```
$ tiny-rogue --simulate 200 --seed 5000
games:       200
victories:   63 (31.5%)
avg depth:   7.45
top killers: ancient dragon 88, goblin archer 23, troll 13, starvation 8, ogre 4
```

A test pins loose bounds on those numbers so a careless tweak that makes the game trivial or
impossible fails CI. The first simulations also found a real bug (the bot walked back and forth
forever to an item it had no room for), which is why the drop command and the "declined items"
rule exist.

## Development

```sh
pip install -e ".[dev]"
pytest -q                  # ~500 tests, about a minute (the balance tests simulate games)
ruff check . && ruff format --check .
```

The code is split so that nearly everything is plain, unit-testable functions. Only
`ui.CursesScreen` touches the terminal. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the
module map and for how to add a monster or an item.

## License

MIT © Lazy Ants
