"""Check the types of the arguments given to Maze.

Maze can be used without the config file, so it cannot trust its
arguments. Like validate_config in a_maze_ing.py, the checks run in
two steps:

    check_arg_types:   Maze.__init__           (Python types, TypeError)
    _check_arg_values: MazeGenerator.__init__  (valid maze, ValueError)

Only the first step is in this file. The second one is in
maze_generator, because it checks the rules of the maze. It compares
and unpacks the values, so Maze runs check_arg_types before it creates
MazeGenerator.
"""


def check_arg_types(
    width: object,
    height: object,
    *,
    entry: object,
    exit_: object,
    perfect: object,
    seed: object,
) -> None:
    """Check that each argument has the type Maze expects.

    The parameters are typed as object because this function is there
    to catch callers that do not follow the type hints of Maze.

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
