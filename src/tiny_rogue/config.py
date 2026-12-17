"""Command-line options and seed selection."""

from __future__ import annotations

import argparse
import hashlib
import secrets
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from . import __version__


@dataclass(frozen=True)
class Options:
    seed: int | None = None
    daily: bool = False
    simulate: int | None = None
    scores: bool = False
    json: bool = False


def daily_seed(day: date) -> int:
    """Everybody who plays on the same calendar day gets the same dungeon."""
    digest = hashlib.sha256(f"tiny-rogue:{day.isoformat()}".encode()).digest()
    return int.from_bytes(digest[:6], "big")


def resolve_seed(options: Options, today: date | None = None) -> int:
    if options.daily:
        return daily_seed(today or date.today())
    if options.seed is not None:
        return options.seed
    return secrets.randbelow(2**32)


def _positive_int(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return value


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="tiny-rogue",
        description="A tiny terminal roguelike: descend eight floors and slay the dragon.",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    which = p.add_mutually_exclusive_group()
    which.add_argument("--seed", type=int, help="play a specific dungeon (reproducible)")
    which.add_argument("--daily", action="store_true", help="play today's shared dungeon")
    p.add_argument(
        "--simulate",
        type=_positive_int,
        metavar="N",
        help="run N headless bot games (seeds start at --seed, default 1) and print statistics",
    )
    p.add_argument("--scores", action="store_true", help="show the high score table and exit")
    p.add_argument("--json", action="store_true", help="print --scores or --simulate as JSON")
    return p


def parse_args(argv: Sequence[str] | None = None) -> Options:
    ns = build_parser().parse_args(argv)
    if ns.simulate and ns.daily:
        build_parser().error("--simulate cannot be combined with --daily")
    if ns.json and not (ns.simulate or ns.scores):
        build_parser().error("--json needs --scores or --simulate")
    return Options(
        seed=ns.seed, daily=ns.daily, simulate=ns.simulate, scores=ns.scores, json=ns.json
    )
