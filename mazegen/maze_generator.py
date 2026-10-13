import random

from .maze_validate import validate_maze_args
from .pattern_ft import pattern_cells

_CLOSED_CELL: int = 15
_FT_PATTERN_CELL: int = 31


class MazeGenerator:
    """Generate mazes of a given size, entry, exit and options.

    The state is kept in private attributes so the caller cannot change
    it; only what the caller needs is exposed.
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
        """Check the arguments, then prepare a closed grid with "42".

        Args:
            width: Maze width in cells.
            height: Maze height in cells.
            entry: Entry cell as (x, y).
            exit_: Exit cell as (x, y).
            perfect: Whether the maze must be perfect.
            seed: Random seed, or None.

        Raises:
            TypeError: If an argument has the wrong type.
            ValueError: If the values do not make a valid maze.
        """
        validate_maze_args(
            width, height, entry=entry, exit_=exit_, perfect=perfect, seed=seed
        )
        self._width = width
        self._height = height
        self._entry = entry
        self._exit = exit_
        self._perfect = perfect
        self._rng = random.Random(seed)
        self._grid = _init_grid(width, height)
        self._has_ft_pattern = any(
            _FT_PATTERN_CELL in row for row in self._grid
        )

    @property
    def width(self) -> int:
        """Return the maze width in cells."""
        return self._width

    @property
    def height(self) -> int:
        """Return the maze height in cells."""
        return self._height

    @property
    def entry(self) -> tuple[int, int]:
        """Return the entry cell as (x, y)."""
        return self._entry

    @property
    def exit(self) -> tuple[int, int]:
        """Return the exit cell as (x, y)."""
        return self._exit

    @property
    def perfect(self) -> bool:
        """Return whether the maze must be perfect."""
        return self._perfect

    @property
    def grid(self) -> list[list[int]]:
        """Return a copy of the grid, indexed as grid[y][x].

        It is a copy so the caller cannot change the maze inside.
        """
        return [row.copy() for row in self._grid]

    @property
    def has_ft_pattern(self) -> bool:
        """Return False if the maze is too small to hold "42"."""
        return self._has_ft_pattern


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
