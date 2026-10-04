"""A-Maze-ing entry point: python3 a_maze_ing.py <config_file>."""

import sys

from config_parse import ConfigError, validate_config


def main() -> int:
    """Read the config, create the generator and run the program.

    Errors are caught only here: ConfigError from the config parser
    and ValueError from MazeGenerator's parameter checks.

    Returns:
        The exit status: 0 on success, 1 on error.
    """
    if len(sys.argv) != 2:
        print("usage: python3 a_maze_ing.py <config_file>", file=sys.stderr)
        return 1
    try:
        config = validate_config(sys.argv[1])
    except ConfigError as e:
        print(f"ConfigError: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
