"""Run the maze application using its configuration file."""

import sys

from mazegen import ConfigError, Maze, MazeError
from maze_view import run_viewer, write_output


def main() -> int:
    """Create, save and interactively display a maze, handling user errors."""
    if len(sys.argv) != 2:
        print("Usage: python3 a_maze_ing.py config.txt", file=sys.stderr)
        return 1
    try:
        maze = Maze.from_config(sys.argv[1])
        write_output(maze, maze.solve())
        return run_viewer(maze)
    except (ConfigError, MazeError, ValueError, OSError) as exc:
        print(f"MazeError: {exc}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
