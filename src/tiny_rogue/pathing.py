"""Breadth-first search helpers on the level grid (8-way movement)."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Collection

from .geometry import Point
from .level import Level

NO_BLOCK: frozenset[Point] = frozenset()


def distance_map(
    level: Level,
    source: Point,
    max_dist: int | None = None,
    blocked: Collection[Point] = NO_BLOCK,
) -> dict[Point, int]:
    """Steps from ``source`` to every reachable tile, optionally limited to ``max_dist``."""
    dist = {source: 0}
    queue = deque([source])
    while queue:
        cur = queue.popleft()
        d = dist[cur]
        if max_dist is not None and d >= max_dist:
            continue
        for nxt in level.neighbours8(cur):
            if nxt in dist or nxt in blocked:
                continue
            dist[nxt] = d + 1
            queue.append(nxt)
    return dist


def find_path(
    level: Level,
    start: Point,
    goal: Point,
    blocked: Collection[Point] = NO_BLOCK,
) -> list[Point] | None:
    """Shortest path as the steps after ``start`` up to and including ``goal``.

    ``goal`` itself may be in ``blocked`` (e.g. a monster standing there) and is still reached.
    Returns ``None`` if unreachable and ``[]`` if already there.
    """
    return nearest(level, start, lambda p: p == goal, blocked, allow_blocked_goal=goal)


def nearest(
    level: Level,
    start: Point,
    predicate: Callable[[Point], bool],
    blocked: Collection[Point] = NO_BLOCK,
    allow_blocked_goal: Point | None = None,
) -> list[Point] | None:
    """Path to the closest tile satisfying ``predicate`` (searching outward from ``start``)."""
    if predicate(start):
        return []
    parent: dict[Point, Point] = {}
    seen = {start}
    queue = deque([start])
    while queue:
        cur = queue.popleft()
        for nxt in level.neighbours8(cur):
            if nxt in seen:
                continue
            if nxt in blocked and nxt != allow_blocked_goal:
                continue
            seen.add(nxt)
            parent[nxt] = cur
            if predicate(nxt):
                return _unwind(parent, start, nxt)
            queue.append(nxt)
    return None


def _unwind(parent: dict[Point, Point], start: Point, end: Point) -> list[Point]:
    path = [end]
    while path[-1] != start:
        path.append(parent[path[-1]])
    path.pop()  # drop start
    path.reverse()
    return path
