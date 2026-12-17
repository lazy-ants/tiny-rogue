"""Run many bot games headlessly and summarise how the game balances."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from functools import partial

from .bot import RunResult, play_bot_game


@dataclass
class SimStats:
    games: int = 0
    wins: int = 0
    deaths: int = 0
    timeouts: int = 0
    total_depth: int = 0
    total_turns: int = 0
    total_score: int = 0
    depth_histogram: Counter[int] = field(default_factory=Counter)
    killers: Counter[str] = field(default_factory=Counter)

    def add(self, r: RunResult) -> None:
        self.games += 1
        self.wins += r.outcome == "won"
        self.deaths += r.outcome == "dead"
        self.timeouts += r.outcome == "timeout"
        self.total_depth += r.depth
        self.total_turns += r.turns
        self.total_score += r.score
        self.depth_histogram[r.depth] += 1
        if r.outcome == "dead":
            self.killers[(r.killed_by or "unknown").removeprefix("a ").removeprefix("an ")] += 1

    @property
    def win_rate(self) -> float:
        return self.wins / self.games if self.games else 0.0

    @property
    def avg_depth(self) -> float:
        return self.total_depth / self.games if self.games else 0.0

    @property
    def avg_turns(self) -> float:
        return self.total_turns / self.games if self.games else 0.0

    @property
    def avg_score(self) -> float:
        return self.total_score / self.games if self.games else 0.0


def stats_dict(stats: SimStats, first_seed: int) -> dict[str, object]:
    """The same numbers as ``format_stats``, unrounded, for scripts."""
    return {
        "games": stats.games,
        "first_seed": first_seed,
        "wins": stats.wins,
        "deaths": stats.deaths,
        "timeouts": stats.timeouts,
        "win_rate": stats.win_rate,
        "avg_depth": stats.avg_depth,
        "avg_turns": stats.avg_turns,
        "avg_score": stats.avg_score,
        "games_by_depth": {str(d): n for d, n in sorted(stats.depth_histogram.items())},
        "killers": dict(sorted(stats.killers.items(), key=lambda kv: (-kv[1], kv[0]))),
    }


def simulate(
    games: int,
    first_seed: int = 1,
    jobs: int = 1,
    max_turns: int = 12_000,
    on_result: Callable[[RunResult], None] | None = None,
) -> SimStats:
    """Play ``games`` bot games with seeds ``first_seed``, ``first_seed + 1``, ..."""
    seeds = range(first_seed, first_seed + games)
    play = partial(play_bot_game, max_turns=max_turns)
    stats = SimStats()
    if jobs > 1:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            results = pool.map(play, seeds, chunksize=max(1, games // (jobs * 4)))
            for r in results:
                stats.add(r)
                if on_result:
                    on_result(r)
    else:
        for seed in seeds:
            r = play(seed)
            stats.add(r)
            if on_result:
                on_result(r)
    return stats


def format_stats(stats: SimStats) -> str:
    lines = [
        f"games:       {stats.games}",
        f"victories:   {stats.wins} ({stats.win_rate:.1%})",
        f"deaths:      {stats.deaths}",
        f"timeouts:    {stats.timeouts}",
        f"avg depth:   {stats.avg_depth:.2f}",
        f"avg turns:   {stats.avg_turns:.0f}",
        f"avg score:   {stats.avg_score:.0f}",
        "deaths by floor:",
    ]
    peak = max(stats.depth_histogram.values(), default=1)
    for depth in sorted(stats.depth_histogram):
        count = stats.depth_histogram[depth]
        lines.append(f"  {depth:>2} {'#' * max(1, round(20 * count / peak)):<20} {count}")
    if stats.killers:
        lines.append("top killers:")
        for name, count in stats.killers.most_common(5):
            lines.append(f"  {name}: {count}")
    return "\n".join(lines)
