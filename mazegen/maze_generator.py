import random

from .pattern_ft import pattern_cells
from .perfect_mazegen import make_perfect

_CLOSED_CELL: int = 15
_FT_PATTERN_CELL: int = 31


class MazeGenerator:
    """Make new grids for one maze setting.

    It keeps only what it needs to generate, not the maze itself:
    Maze holds the grid and asks for a new one with generate().

    Only Maze creates it, after check_arg_types. The values are checked
    here, but the types are not.
    """

    def __init__(
        self,
        width: int,
        height: int,
        *,
        entry: tuple[int, int],
        exit_: tuple[int, int],
        perfect: bool,
        seed: int | None = None,
    ) -> None:
        """Check the values, then keep them for generate().

        Args:
            width: Maze width in cells.
            height: Maze height in cells.
            entry: Entry cell as (x, y).
            exit_: Exit cell as (x, y).
            perfect: Whether the maze must be perfect.
            seed: Random seed, or None.

        Raises:
            ValueError: If the values do not make a valid maze.
        """
        _check_arg_values(width, height, entry=entry, exit_=exit_)
        self._width = width
        self._height = height
        self._entry = entry
        self._exit = exit_
        self._perfect = perfect
        self._rng = random.Random(seed)

    def generate(self) -> list[list[int]]:
        """Return a new grid, indexed as grid[y][x].

        The paths are carved by make_perfect from the closed start.

        Returns:
            The new grid. Maze keeps it; the generator does not.
        """
        grid = _init_grid(self._width, self._height)
        make_perfect(grid, self._entry, self._rng)
        return grid


def _check_arg_values(
    width: int,
    height: int,
    *,
    entry: tuple[int, int],
    exit_: tuple[int, int],
) -> None:
    """Check that the values make a valid maze.

    The values are compared and unpacked, so the types must be right
    first: Maze runs check_arg_types before it creates MazeGenerator.
    perfect and seed are not checked here: once their types are right,
    every value is usable (random.Random accepts any int).

    Args:
        width: Maze width in cells.
        height: Maze height in cells.
        entry: Entry cell as (x, y).
        exit_: Exit cell as (x, y).

    Raises:
        ValueError: If the size is not positive, entry or exit is
            outside the maze or on the "42" pattern, or entry and exit
            are the same cell.
    """
    for name, size in (("width", width), ("height", height)):
        if size <= 0:
            raise ValueError(f"{name}: must be positive, got {size}")
    _check_in_maze("entry", entry, width, height)
    _check_in_maze("exit", exit_, width, height)
    if entry == exit_:
        raise ValueError(f"entry and exit must be different, both are {entry}")
    cells = pattern_cells(width, height)
    for name, cell in (("entry", entry), ("exit", exit_)):
        if cell in cells:
            raise ValueError(f'{name}: {cell} is on the "42" pattern')


def _check_in_maze(
    name: str, cell: tuple[int, int], width: int, height: int
) -> None:
    """Raise ValueError unless cell is inside a width x height maze."""
    x, y = cell
    if not (0 <= x < width and 0 <= y < height):
        raise ValueError(
            f"{name}: {cell} is outside the maze "
            f"(x: 0-{width - 1}, y: 0-{height - 1})"
        )


def _init_grid(width: int, height: int) -> list[list[int]]:
    """Return a grid of closed cells with the "42" pattern in the middle.

    Every cell is set to 15 (all four walls closed), and the cells
    returned by pattern_cells are set to 31 instead. If the maze is too
    small for "42", the grid has no 31 at all.

    Args:
        width: Number of columns.
        height: Number of rows.

    Returns:
        The grid, indexed as grid[y][x].
    """
    grid = [[_CLOSED_CELL] * width for _ in range(height)]
    for x, y in pattern_cells(width, height):
        grid[y][x] = _FT_PATTERN_CELL
    return grid
