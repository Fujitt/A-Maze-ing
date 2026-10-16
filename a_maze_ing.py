"""A-Maze-ing entry point: python3 a_maze_ing.py <config_file>."""

import sys

from mazegen import ConfigError, Maze, MazeError


def main() -> int:
    """Read the config, create the maze and run the program.

    Errors are caught only here: ConfigError from reading the config
    and MazeError from Maze.

    Returns:
        The exit status: 0 on success, 1 on error.
    """
    if len(sys.argv) != 2:
        print("usage: python3 a_maze_ing.py <config_file>", file=sys.stderr)
        return 1
    try:
        maze = Maze.from_config(sys.argv[1])
    # ConfigErrorはMazeErrorのサブクラスなので、先に捕まえる。
    except ConfigError as e:
        print(f"ConfigError: {e}", file=sys.stderr)
        return 1
    except MazeError as e:
        print(f"MazeError: {e}", file=sys.stderr)
        return 1

    """Test to Check if Initialization Was Successful"""
    print(maze.grid)

    return 0


if __name__ == "__main__":
    sys.exit(main())
