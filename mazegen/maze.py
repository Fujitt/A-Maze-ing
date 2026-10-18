from . import solver, walls
from .errors import MazeError
from .maze_generator import MazeGenerator
from .maze_validate import check_arg_types


class Maze:
    """A maze that can be regenerated and solved.

    This is the class callers outside mazegen create. It holds the maze
    itself and keeps a MazeGenerator to make a new grid on demand.
    The state is kept in private attributes so the caller cannot change
    it; only what the caller needs is exposed.

    It is created from the values one by one. Reading a config file is
    left to the caller.

    The wall bits and the "42" cell value are class constants, so the
    caller can read grid without importing mazegen.walls.
    """

    NORTH: int = walls.NORTH
    EAST: int = walls.EAST
    SOUTH: int = walls.SOUTH
    WEST: int = walls.WEST
    FT_PATTERN_CELL: int = walls.FT_PATTERN_CELL

    def __init__(
        self,
        width: int,
        height: int,
        *,
        entry: tuple[int, int],
        exit_: tuple[int, int],
        perfect: bool = False,
        seed: int | None = None,
    ) -> None:
        """Check the arguments, then generate the first maze.

        The types are checked here, and the values in MazeGenerator,
        so a wrong type is caught before any value is compared.

        Args:
            width: Maze width in cells.
            height: Maze height in cells.
            entry: Entry cell as (x, y).
            exit_: Exit cell as (x, y).
            perfect: Whether the maze must be perfect. False by default,
                so an imperfect maze is made when it is not given.
            seed: Random seed, or None.

        Raises:
            MazeError: If an argument has the wrong type, the values do
                not make a valid maze, or the first maze cannot be
                generated.
        """
        try:
            check_arg_types(
                width,
                height,
                entry=entry,
                exit_=exit_,
                perfect=perfect,
                seed=seed,
            )
        except TypeError as e:
            raise MazeError(e)
        try:
            self._generator = MazeGenerator(
                width,
                height,
                entry=entry,
                exit_=exit_,
                perfect=perfect,
                seed=seed,
            )
        except ValueError as e:
            raise MazeError(e)
        self._width = width
        self._height = height
        self._entry = entry
        self._exit = exit_
        self._perfect = perfect
        self.generate()

    def generate(self) -> None:
        """Replace the grid with a new one and solve it.

        The seed is not reset, so each call gives the next maze of the
        same random sequence. The grid and its solution are replaced
        together, only after the new grid is solved, so a failure
        leaves the previous maze as it was.

        Raises:
            MazeError: If the new grid cannot be generated or is invalid,
                or the exit cannot be reached.
        """
        try:
            grid = self._generator.generate()
        except ValueError as e:
            raise MazeError(e)
        try:
            solution = solver.solve({
                "entry": list(self._entry),
                "exit": list(self._exit),
                "grid": [row.copy() for row in grid],
            })
        except ValueError as e:
            raise MazeError(e)
        self._grid = grid
        self._solution = solution

    def solve(self) -> str:
        """Return the shortest path found when the maze was generated.

        Returns:
            The path as N, E, S and W letters.
        """
        return self._solution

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
        """Return False if the maze is too small to hold "42".

        The grid itself is checked: the "42" cells stay FT_PATTERN_CELL,
        since carving never opens their walls.
        """
        return any(walls.FT_PATTERN_CELL in row for row in self._grid)
