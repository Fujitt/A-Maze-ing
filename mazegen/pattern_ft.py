"""Shape and position of the "42" pattern drawn in the maze.

The position of "42" depends only on the maze size, so it can be
computed before the maze exists. maze_generator uses pattern_cells to
draw "42" and maze_validate uses it to reject an entry or exit on it.
"""

_FORTY_CELL_SET: list[str] = [
    "#..",
    "#..",
    "###",
    "..#",
    "..#"
]

_TWO_CELL_SET: list[str] = [
    "###",
    "..#",
    "###",
    "#..",
    "###"
]

# Size of "42": "4", a gap, then "2" side by side.
_DIGIT_GAP: int = 1
_PATTERN_WIDTH: int = (
    len(_FORTY_CELL_SET[0]) + _DIGIT_GAP + len(_TWO_CELL_SET[0])
)
_PATTERN_HEIGHT: int = len(_FORTY_CELL_SET)

# Free cells between "42" and the outer border, so the maze is not cut.
_PATTERN_MARGIN: int = 1

# Smallest maze that can hold "42".
_MIN_MAZE_WIDTH: int = _PATTERN_WIDTH + 2 * _PATTERN_MARGIN
_MIN_MAZE_HEIGHT: int = _PATTERN_HEIGHT + 2 * _PATTERN_MARGIN


def pattern_cells(width: int, height: int) -> set[tuple[int, int]]:
    """Return the cells of the "42" pattern in the middle of the maze.

    If the maze is smaller than _MIN_MAZE_WIDTH x _MIN_MAZE_HEIGHT,
    "42" does not fit and the set is empty. When the width and
    _PATTERN_WIDTH differ in parity, the gap between "4" and "2" gets
    one extra cell so the pattern is centred horizontally.

    Args:
        width: Number of columns.
        height: Number of rows.

    Returns:
        The cells of "42" as (x, y).
    """
    if width < _MIN_MAZE_WIDTH or height < _MIN_MAZE_HEIGHT:
        return set()
    gap = _DIGIT_GAP + (width - _PATTERN_WIDTH) % 2
    pattern = [
        four + "." * gap + two
        for four, two in zip(_FORTY_CELL_SET, _TWO_CELL_SET)
    ]
    left = (width - len(pattern[0])) // 2
    top = (height - _PATTERN_HEIGHT) // 2
    return {
        (left + dx, top + dy)
        for dy, row in enumerate(pattern)
        for dx, char in enumerate(row)
        if char == "#"
    }
