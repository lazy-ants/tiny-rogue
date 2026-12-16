import pytest

from tiny_rogue.tiles import Tile, glyph, is_transparent, is_walkable


def test_wall_blocks_movement_and_sight():
    assert not is_walkable(Tile.WALL)
    assert not is_transparent(Tile.WALL)


@pytest.mark.parametrize("tile", [Tile.FLOOR, Tile.STAIRS_DOWN])
def test_open_tiles_are_walkable_and_transparent(tile):
    assert is_walkable(tile)
    assert is_transparent(tile)


def test_every_tile_has_a_distinct_single_char_glyph():
    glyphs = [glyph(t) for t in Tile]
    assert all(len(g) == 1 for g in glyphs)
    assert len(set(glyphs)) == len(Tile)
