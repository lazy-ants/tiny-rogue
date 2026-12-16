"""Entry point: ``tiny-rogue`` / ``python -m tiny_rogue``."""

from __future__ import annotations

import os
import sys
from collections.abc import Sequence

from . import ui
from .config import Options, parse_args, resolve_seed
from .game import Game
from .highscores import HighScores
from .simulate import format_stats, simulate
from .view import format_scores


def _run_simulation(options: Options) -> int:
    first = options.seed if options.seed is not None else 1
    jobs = min(os.cpu_count() or 1, options.simulate or 1)
    print(format_stats(simulate(options.simulate or 1, first_seed=first, jobs=jobs)))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    options = parse_args(argv)
    if options.scores:
        print(format_scores(HighScores().load()))
        return 0
    if options.simulate:
        return _run_simulation(options)
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print("tiny-rogue needs an interactive terminal.", file=sys.stderr)
        return 1
    seed = resolve_seed(options)
    game = Game(seed)
    ui.play(game)
    print(f"Seed {seed} (replay with: tiny-rogue --seed {seed})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
