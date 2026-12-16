"""Style names used by ``view`` mapped to terminal colours and attributes."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Look:
    fg: str = "default"
    bold: bool = False
    dim: bool = False
    reverse: bool = False


THEME: dict[str, Look] = {
    "plain": Look(),
    "wall": Look("white"),
    "wall_dim": Look("blue", dim=True),
    "floor": Look("white", dim=True),
    "floor_dim": Look("blue", dim=True),
    "stairs": Look("cyan", bold=True),
    "stairs_dim": Look("cyan", dim=True),
    "player": Look("yellow", bold=True),
    "monster": Look("red", bold=True),
    "boss": Look("magenta", bold=True),
    "item": Look("green", bold=True),
    "gold": Look("yellow"),
    "trap": Look("red"),
    "title": Look("yellow", bold=True),
    "hud": Look(),
    "hud_dim": Look(dim=True),
    "hud_good": Look("green"),
    "hud_warn": Look("yellow", bold=True),
    "hud_danger": Look("red", bold=True),
    "log": Look(dim=True),
    "log_new": Look(bold=True),
    "overlay": Look(reverse=True),
    "overlay_title": Look(bold=True, reverse=True),
    "overlay_dim": Look(dim=True, reverse=True),
}

COLOR_NAMES = ("default", "black", "red", "green", "yellow", "blue", "magenta", "cyan", "white")


def look_for(style: str) -> Look:
    """Unknown styles fall back to plain text instead of crashing the renderer."""
    return THEME.get(style, THEME["plain"])
