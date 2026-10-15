import random

from .walls import CLOSED_CELL, DIRECTIONS, break_wall, is_path_cell


def break_candidate(
    grid: list[list[int]],
    cell: tuple[int, int]
) -> list[tuple[int, int]]:
    """Return the cells next to cell that the search has not reached.

    A cell the search has reached has at least one wall opened, so a
    cell not reached yet is still CLOSED_CELL. "42" cells are
    FT_PATTERN_CELL, so they are never returned.

    Args:
        grid: Grid being carved, indexed as grid[y][x].
        cell: Current cell (x, y) of the search.

    Returns:
        The cells (x, y), in the order of DIRECTIONS (N, E, S, W).
    """
    x, y = cell
    return [
        (x + dx, y + dy)
        for dx, dy, _, _ in DIRECTIONS
        if is_path_cell(grid, (x + dx, y + dy))
        and grid[y + dy][x + dx] == CLOSED_CELL
    ]


def make_perfect(
    grid: list[list[int]],
    start: tuple[int, int],
    rng: random.Random,
) -> None:
    """Carve a perfect maze into grid with a depth-first search.

    grid is changed in place. The maze size is taken from grid.

    Args:
        grid: Grid from _init_grid, indexed as grid[y][x].
        start: Cell (x, y) where the search starts. Must not be a
            "42" cell.
        rng: Random generator of MazeGenerator, so the same seed gives
            the same maze.
    """
    cell_stack: list[tuple[int, int]] = [start]
    while cell_stack:
        target_cell = cell_stack[-1]
        candidate_list = break_candidate(grid, target_cell)
        if not candidate_list:
            del cell_stack[-1]
            continue
        else:
            next_cell = rng.choice(candidate_list)
            break_wall(grid, target_cell, next_cell)
            cell_stack.append(next_cell)
