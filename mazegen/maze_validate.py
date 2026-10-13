"""Check the arguments given to MazeGenerator.

MazeGenerator can be used without the config file, so it cannot trust
its arguments. Like validate_config, the checks run in two steps:

    check_arg_types:  arguments -> None  (Python types, TypeError)
    check_arg_values: arguments -> None  (valid maze, ValueError)

check_arg_values compares and unpacks the values, so it must run after
check_arg_types. validate_maze_args runs both in this order.
"""

from .pattern_ft import pattern_cells


def validate_maze_args(
    width: int,
    height: int,
    *,
    entry: tuple[int, int],
    exit_: tuple[int, int],
    perfect: bool,
    seed: int | None,
) -> None:
    """Check the types of the arguments, then their values.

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
    check_arg_types(
        width, height, entry=entry, exit_=exit_, perfect=perfect, seed=seed
    )
    check_arg_values(width, height, entry=entry, exit_=exit_)


def check_arg_types(
    width: object,
    height: object,
    *,
    entry: object,
    exit_: object,
    perfect: object,
    seed: object,
) -> None:
    """Check that each argument has the type MazeGenerator expects.

    The parameters are typed as object because this function is there
    to catch callers that do not follow the type hints of MazeGenerator.

    Args:
        width: Expected to be an int.
        height: Expected to be an int.
        entry: Expected to be a tuple of two ints.
        exit_: Expected to be a tuple of two ints.
        perfect: Expected to be a bool.
        seed: Expected to be an int or None.

    Raises:
        TypeError: If an argument has the wrong type.
    """
    _check_int("width", width)
    _check_int("height", height)
    _check_coord("entry", entry)
    _check_coord("exit", exit_)
    if not isinstance(perfect, bool):
        raise TypeError(f"perfect: expected bool, got {_type_name(perfect)}")
    if seed is not None and not _is_int(seed):
        raise TypeError(f"seed: expected int or None, got {_type_name(seed)}")


def check_arg_values(
    width: int,
    height: int,
    *,
    entry: tuple[int, int],
    exit_: tuple[int, int],
) -> None:
    """Check that the values make a valid maze.

    Run check_arg_types first. perfect and seed are not checked here:
    once their types are right, every value is usable (random.Random
    accepts any int).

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


def _is_int(value: object) -> bool:
    """Return True if value is an int but not a bool."""
    # bool is a subclass of int, so isinstance(True, int) is True.
    return isinstance(value, int) and not isinstance(value, bool)


def _type_name(value: object) -> str:
    """Return the name of the type of value, for error messages."""
    return type(value).__name__


def _check_int(name: str, value: object) -> None:
    """Raise TypeError unless value is an int."""
    if not _is_int(value):
        raise TypeError(f"{name}: expected int, got {_type_name(value)}")


def _check_coord(name: str, value: object) -> None:
    """Raise TypeError unless value is a tuple of two ints."""
    if not isinstance(value, tuple) or len(value) != 2:
        raise TypeError(f"{name}: expected a tuple (x, y), got {value!r}")
    if not (_is_int(value[0]) and _is_int(value[1])):
        raise TypeError(f"{name}: expected two ints, got {value!r}")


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
