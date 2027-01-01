# Changelog

## 0.2.2

### Fixed
- The ninth item in the pack, `i`, could be neither used nor dropped: the letter closed the pack instead.
- Three lines of the help screen were cut off, among them how to attack and the symbol for scrolls.
- When the score table cannot be written, the end screen says so. It used to say "not good enough for the top ten".
- Resizing the window no longer closes the help, the pack or the end screen, and is not an answer to "Really quit?".

## 0.2.1

### Fixed
- One press of `r` (rest) could starve you to death. Resting now stops when hunger gets worse, HP drops
  or anything else is reported, and is refused when you are too hungry to heal.
- Goblin archers and the dragon could hit you from the far diagonals, where you could not see them.
- Monsters no longer keep hitting you "for 0" after the blow that killed you.
- The death screen and the score table say "an ogre" and "an ancient dragon".
- Ctrl-C quits cleanly and prints the seed instead of a Python traceback.

The same seed and keys can play out differently than in 0.2.0. The autopilot now wins 31.5% of the
200 reference games (27.5% before).

## 0.2.0

### Added
- `--json` for `--scores` and `--simulate`, for scripts and other tools.

### Fixed
- A high score table with rows of the wrong type no longer crashes the game; those rows are skipped.
- A damaged high score table is kept as it is instead of being overwritten.
- An incomplete row skips only itself and no longer discards the whole table.

## 0.1.0

First release.
