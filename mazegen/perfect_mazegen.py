import random


def break_wall(
        grid: list[list[int]],
    cell_start: tuple[int, int],
    cell_goal: tuple[int, int]
) -> None:


def break_candidate(
    grid: list[list[int]],
    cell: tuple[int, int]
) -> list[tuple[int, int]]:
    pass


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
