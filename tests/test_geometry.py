from tiny_rogue.geometry import DIRS_4, DIRS_8, add, chebyshev, line, manhattan


def test_add():
    assert add((2, 3), (-1, 1)) == (1, 4)


def test_distances():
    assert chebyshev((0, 0), (3, -4)) == 4
    assert manhattan((0, 0), (3, -4)) == 7
    assert chebyshev((5, 5), (5, 5)) == 0


def test_direction_sets():
    assert len(DIRS_4) == 4
    assert len(set(DIRS_8)) == 8
    assert (0, 0) not in DIRS_8


def test_line_includes_both_ends_and_is_connected():
    pts = line((1, 1), (6, 4))
    assert pts[0] == (1, 1)
    assert pts[-1] == (6, 4)
    for a, b in zip(pts, pts[1:], strict=False):
        assert chebyshev(a, b) == 1


def test_line_single_point_and_reverse_length():
    assert line((3, 3), (3, 3)) == [(3, 3)]
    assert len(line((0, 0), (7, 2))) == len(line((7, 2), (0, 0))) == 8


def test_line_axis_aligned():
    assert line((0, 2), (3, 2)) == [(0, 2), (1, 2), (2, 2), (3, 2)]
    assert line((4, 4), (4, 1)) == [(4, 4), (4, 3), (4, 2), (4, 1)]
