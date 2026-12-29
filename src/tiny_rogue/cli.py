"""Entry point: ``tiny-rogue`` / ``python -m tiny_rogue``."""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Sequence
from dataclasses import asdict

from . import ui
from .config import Options, parse_args, resolve_seed
from .game import Game
from .highscores import HighScores
from .simulate import format_stats, simulate, stats_dict
from .view import format_scores


def _run_simulation(options: Options) -> int:
    first = options.seed if options.seed is not None else 1
    jobs = min(os.cpu_count() or 1, options.simulate or 1)
    stats = simulate(options.simulate or 1, first_seed=first, jobs=jobs)
    print(json.dumps(stats_dict(stats, first), indent=2) if options.json else format_stats(stats))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    options = parse_args(argv)
    if options.scores:
        entries = HighScores().load()
        if options.json:
            print(json.dumps([asdict(e) for e in entries], indent=2))
        else:
            print(format_scores(entries))
        return 0
    if options.simulate:
        return _run_simulation(options)
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print("tiny-rogue needs an interactive terminal.", file=sys.stderr)
        return 1
    seed = resolve_seed(options)
    game = Game(seed)
    status = 0
    try:
        ui.play(game)
    except KeyboardInterrupt:  # Ctrl-C quits; curses has already restored the terminal
        status = 130
    print(f"Seed {seed} (replay with: tiny-rogue --seed {seed})")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
