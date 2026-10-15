"""Cell values and wall operations shared by every kind of maze.

make_perfect and make_imperfect both carve the grid with these, so
they are kept apart from either of them.
"""

CLOSED_CELL: int = 15
FT_PATTERN_CELL: int = 31

# Wall bits of a cell, as in the output file.
NORTH: int = 0b0001
EAST: int = 0b0010
SOUTH: int = 0b0100
WEST: int = 0b1000

# For each direction: (dx, dy, wall of the cell, wall of the cell next
# to it on that side). Both sides share one wall.
DIRECTIONS: tuple[tuple[int, int, int, int], ...] = (
    (0, -1, NORTH, SOUTH),
    (1, 0, EAST, WEST),
    (0, 1, SOUTH, NORTH),
    (-1, 0, WEST, EAST),
)


def is_path_cell(grid: list[list[int]], cell: tuple[int, int]) -> bool:
    """Return whether cell is inside the grid and not a "42" cell.

    Only these cells can be part of a path, so a wall is opened only
    between two of them.

    Args:
        grid: Grid indexed as grid[y][x].
        cell: Cell as (x, y). It may be outside the grid.

    Returns:
        True if cell is inside the grid and not FT_PATTERN_CELL.
    """
    x, y = cell
    return (
        0 <= y < len(grid)
        and 0 <= x < len(grid[0])
        and grid[y][x] != FT_PATTERN_CELL
    )


def break_wall(
    grid: list[list[int]],
    cell_start: tuple[int, int],
    cell_goal: tuple[int, int]
) -> None:
    """Open the wall between two cells next to each other.

    The wall is stored in both cells, so the bit is cleared on both
    sides: the wall of cell_start that faces cell_goal, and the
    opposite wall of cell_goal. grid is changed in place.

    Args:
        grid: Grid indexed as grid[y][x].
        cell_start: Cell (x, y) the wall is opened from.
        cell_goal: Cell (x, y) next to cell_start.

    Raises:
        ValueError: If cell_goal is not next to cell_start.
    """
    x, y = cell_start
    goal_x, goal_y = cell_goal
    for dx, dy, wall, opposite in DIRECTIONS:
        if (x + dx, y + dy) == cell_goal:
            grid[y][x] &= ~wall
            grid[goal_y][goal_x] &= ~opposite
            return
    raise ValueError(f"{cell_goal} is not next to {cell_start}")
