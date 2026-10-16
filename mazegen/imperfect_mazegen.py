"""Open more walls of a perfect maze to make it imperfect.

These are the parts of the old MazeGenerator in generator.py that only
an imperfect maze needs, rewritten as functions on the grid. The parts
make_perfect also uses (break_wall, is_path_cell) are in walls.py.
"""

import random

from .walls import (
    DIRECTIONS, EAST, FT_PATTERN_CELL, SOUTH, break_wall, is_path_cell,
)

# Fewest loops an imperfect maze must have.
MIN_LOOPS: int = 2
# Most dead ends an imperfect maze may keep, not counting the ones that
# cannot be opened (see count_loops_and_dead_ends).
MAX_DEAD_ENDS: int = 2
# Side of the square that must not be fully open.
OPEN_AREA_SIZE: int = 3


def make_imperfect(grid: list[list[int]], rng: random.Random) -> None:
    """Open more walls of a perfect maze to remove dead ends and add loops.

    First each dead end gets one more wall opened, then walls are
    opened until the maze has MIN_LOOPS loops. A wall that would make
    a fully open OPEN_AREA_SIZE x OPEN_AREA_SIZE square stays closed,
    so the result can still have too few loops or too many dead ends:
    then ValueError is raised. grid is changed in place, even when the
    result is rejected.

    Args:
        grid: Perfect maze from make_perfect, indexed as grid[y][x].
        rng: Random generator of MazeGenerator, so the same seed gives
            the same maze.

    Raises:
        ValueError: If no maze of this size can have MIN_LOOPS loops
            (checked before any wall is opened), or the result has
            fewer than MIN_LOOPS loops or more than MAX_DEAD_ENDS dead
            ends.
    """
    if loop_capacity(grid) < MIN_LOOPS:
        raise ValueError(
            f"a {len(grid[0])}x{len(grid)} maze cannot have {MIN_LOOPS} "
            "loops; make it larger or perfect"
        )
    cells = _path_cells(grid)
    rng.shuffle(cells)
    for cell in cells:
        if _count_open_walls(grid, cell) == 1:
            _break_random_wall(grid, cell, rng)
    loops, _ = count_loops_and_dead_ends(grid)
    for cell in cells:
        if loops >= MIN_LOOPS:
            break
        if _break_random_wall(grid, cell, rng):
            loops += 1
    loops, dead_ends = count_loops_and_dead_ends(grid)
    if loops < MIN_LOOPS or dead_ends > MAX_DEAD_ENDS:
        raise ValueError(
            f"need at least {MIN_LOOPS} loops and at most {MAX_DEAD_ENDS} "
            f"dead ends, got {loops} and {dead_ends}; try another seed"
        )


def count_loops_and_dead_ends(grid: list[list[int]]) -> tuple[int, int]:
    """Return how many loops and dead ends the maze has.

    The maze must be connected, since loops are counted as
    (open walls) - (cells) + 1. A dead end surrounded only by the
    border and "42" cannot be opened, so it is not counted.

    Args:
        grid: Connected maze, indexed as grid[y][x].

    Returns:
        (loops, dead ends).
    """
    cells = _path_cells(grid)
    open_walls_twice = 0
    dead_ends = 0
    for cell in cells:
        open_walls = _count_open_walls(grid, cell)
        open_walls_twice += open_walls
        if open_walls == 1 and _closed_neighbours(grid, cell):
            dead_ends += 1
    return open_walls_twice // 2 - len(cells) + 1, dead_ends


def loop_capacity(grid: list[list[int]]) -> int:
    """Return the most loops a maze on this grid can have.

    It is the number of loops when every wall between two path cells
    is open. It depends only on the size and the "42" cells, so it can
    be computed on the closed grid before carving. If it is below
    MIN_LOOPS, no imperfect maze of this size is possible.

    Args:
        grid: Grid indexed as grid[y][x].

    Returns:
        The number of loops, or less than 1 if none is possible.
    """
    cells = _path_cells(grid)
    walls = 0
    for x, y in cells:
        for neighbour in ((x + 1, y), (x, y + 1)):
            if is_path_cell(grid, neighbour):
                walls += 1
    return walls - len(cells) + 1


def _path_cells(grid: list[list[int]]) -> list[tuple[int, int]]:
    """Return every cell (x, y) that is not a "42" cell, row by row."""
    return [
        (x, y)
        for y, row in enumerate(grid)
        for x, value in enumerate(row)
        if value != FT_PATTERN_CELL
    ]


def _count_open_walls(grid: list[list[int]], cell: tuple[int, int]) -> int:
    """Return how many of the four walls of cell are open."""
    x, y = cell
    return sum(1 for _, _, wall, _ in DIRECTIONS if not grid[y][x] & wall)


def _closed_neighbours(
    grid: list[list[int]], cell: tuple[int, int]
) -> list[tuple[int, int]]:
    """Return the path cells next to cell with a closed wall between."""
    x, y = cell
    return [
        (x + dx, y + dy)
        for dx, dy, wall, _ in DIRECTIONS
        if is_path_cell(grid, (x + dx, y + dy)) and grid[y][x] & wall
    ]


def _break_random_wall(
    grid: list[list[int]], cell: tuple[int, int], rng: random.Random
) -> bool:
    """Open one closed wall of cell, tried in random order.

    Returns:
        True if a wall was opened, False if none could be.
    """
    neighbours = _closed_neighbours(grid, cell)
    rng.shuffle(neighbours)
    for neighbour in neighbours:
        if _try_break_wall(grid, cell, neighbour):
            return True
    return False


def _try_break_wall(
    grid: list[list[int]],
    cell: tuple[int, int],
    neighbour: tuple[int, int],
) -> bool:
    """Open the wall between two cells unless it makes an open area.

    Returns:
        True if the wall was opened, False if it was left closed.
    """
    x, y = cell
    neighbour_x, neighbour_y = neighbour
    before = grid[y][x], grid[neighbour_y][neighbour_x]
    break_wall(grid, cell, neighbour)
    if _has_open_area(grid, cell, neighbour):
        grid[y][x], grid[neighbour_y][neighbour_x] = before
        return False
    return True


def _has_open_area(
    grid: list[list[int]],
    cell: tuple[int, int],
    neighbour: tuple[int, int],
) -> bool:
    """Return whether a fully open square lies on cell or neighbour.

    Only the squares that hold one of the two cells are checked: when
    the wall between them is opened, no other square changes.
    """
    x, y = cell
    neighbour_x, neighbour_y = neighbour
    last = OPEN_AREA_SIZE - 1
    tops = range(
        max(0, min(y, neighbour_y) - last),
        min(max(y, neighbour_y), len(grid) - OPEN_AREA_SIZE) + 1,
    )
    lefts = range(
        max(0, min(x, neighbour_x) - last),
        min(max(x, neighbour_x), len(grid[0]) - OPEN_AREA_SIZE) + 1,
    )
    return any(
        _is_open_square(grid, left, top) for top in tops for left in lefts
    )


def _is_open_square(grid: list[list[int]], left: int, top: int) -> bool:
    """Return whether the square at (left, top) has no wall inside.

    "42" cells have every wall closed, so a square on them is never
    open.
    """
    right = left + OPEN_AREA_SIZE - 1
    bottom = top + OPEN_AREA_SIZE - 1
    for y in range(top, bottom + 1):
        for x in range(left, right + 1):
            if x < right and grid[y][x] & EAST:
                return False
            if y < bottom and grid[y][x] & SOUTH:
                return False
    return True
