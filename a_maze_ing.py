"""A-Maze-ing entry point: python3 a_maze_ing.py <config_file>.

The configuration file is read here, outside the mazegen package, so
the reusable package does not need to know anything about the config
format. main reads the file with validate_config, then passes each
value to Maze.

Pipeline (nothing is caught inside it; main catches ConfigError):
    try_open_config:         path      -> list[str]       (I/O errors)
    parse_format_file:       list[str] -> dict[str, str]  (KEY=VALUE format)
    Config.check_value_file: dict      -> Config          (keys, types,
                                                           OUTPUT_FILE)

Whether the values make a valid maze (positive size, ENTRY/EXIT inside
the grid, ENTRY != EXIT) is checked by Maze, not here.
"""
from __future__ import annotations
import os
import sys
from dataclasses import dataclass
from typing import ClassVar
from mazegen import Maze, MazeError

import re
import shutil
from pathlib import Path

from mazegen.walls import EAST, NORTH, SOUTH, WEST, FT_PATTERN_CELL

COLORS: dict[str, str] = {"white": "37",
                          "cyan": "36", "yellow": "33", "magenta": "35"}
STEPS = {"N": (0, -1, NORTH, SOUTH), "E": (1, 0, EAST, WEST),
         "S": (0, 1, SOUTH, NORTH), "W": (-1, 0, WEST, EAST)}
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def trace_path(maze: Maze) -> list[tuple[int, int]]:
    """Validate and return the shortest route, including both endpoints."""
    grid = maze.grid
    x, y = maze.entry
    route = [(x, y)]
    for step in maze.solve():
        dx, dy, side, opposite = STEPS[step]
        nx, ny = x + dx, y + dy
        if (not (0 <= nx < maze.width and 0 <= ny < maze.height)
                or grid[y][x] & side or grid[ny][nx] & opposite):
            raise ValueError("The solution crosses a wall or boundary.")
        x, y = nx, ny
        route.append((x, y))
    if (x, y) != maze.exit:
        raise ValueError("The solution does not reach the exit.")
    return route


def write_output(maze: Maze, path: str, output_file: str) -> None:
    """
    Write the required hexadecimal grid and shortest route with LF endings.
    """
    if output_file is None:
        raise ValueError("OUTPUT_FILE is required for file output.")
    trace_path(maze)
    lines = ["".join(format(v & 15, "x") for v in row) for row in maze.grid]
    lines.extend(("", f"{maze.entry[0]},{maze.entry[1]}",
                  f"{maze.exit[0]},{maze.exit[1]}", path))
    with Path(output_file).open("w", encoding="utf-8", newline="\n") as out:
        out.write("\n".join(lines) + "\n")


def render_maze(maze: Maze, show_path: bool = True,
                color: str = "white", ansi: bool = False) -> str:
    """
    Render shared walls, 42 blocks, entry/exit and optional shortest path.
    """
    if color not in COLORS:
        raise ValueError("Unknown wall colour.")
    grid = maze.grid
    stride_x, stride_y = 4, 2
    canvas = [[" "] * (maze.width * stride_x + 1)
              for _ in range(maze.height * stride_y + 1)]
    for y, row in enumerate(grid):
        for x, cell in enumerate(row):
            left, top = x * stride_x, y * stride_y
            for iy in (top, top + stride_y):
                for ix in (left, left + stride_x):
                    canvas[iy][ix] = "+"
            for dx in range(1, stride_x):
                if cell & NORTH:
                    canvas[top][left + dx] = "-"
                if cell & SOUTH:
                    canvas[top + stride_y][left + dx] = "-"
            if cell & WEST:
                canvas[top + 1][left] = "|"
            if cell & EAST:
                canvas[top + 1][left + stride_x] = "|"
            if cell == FT_PATTERN_CELL:
                for dx in range(1, stride_x):
                    canvas[top + 1][left + dx] = "#"
    route = trace_path(maze)
    if show_path:
        px, py = route[0][0] * stride_x + 2, route[0][1] * stride_y + 1
        canvas[py][px] = "."
        for x, y in route[1:]:
            tx, ty = x * stride_x + 2, y * stride_y + 1
            while (px, py) != (tx, ty):
                if px < tx:
                    px += 1
                elif px > tx:
                    px -= 1
                elif py < ty:
                    py += 1
                else:
                    py -= 1
                canvas[py][px] = "."
    for (x, y), marker in ((maze.entry, "S"), (maze.exit, "G")):
        canvas[y * stride_y + 1][x * stride_x + 2] = marker
    if not ansi:
        return "\n".join("".join(row) for row in canvas)
    return "\n".join("".join(
        f"\033[{COLORS[color]}m{char}\033[0m" if char in "+-|" else char
        for char in row) for row in canvas)


def run_viewer(maze: Maze, output_file: str) -> int:
    """
    Save first maze, then redraw with interactive regeneration and toggles.
    """
    tty = sys.stdin.isatty() \
        and sys.stdout.isatty() \
        and os.getenv("TERM") != "dumb"
    ansi = tty and "NO_COLOR" not in os.environ
    color_names = list(COLORS)
    color_index = 0
    show_path = True
    message = ""
    alternate = tty
    interrupted = False
    if alternate:
        print("\033[?1049h", end="", flush=True)
    try:
        while True:
            path = maze.solve()
            screen = render_maze(
                maze, show_path, color_names[color_index], ansi)
            footer = (
                f"\nMaze: {maze.width}x{maze.height} "
                f"({'perfect' if maze.perfect else 'imperfect'}) | "
                f"Shortest path: {len(path)} steps | "
                f"Color: {color_names[color_index]}\n"
                "r: Regenerate  p: Show/hide path  c: Wall color  q: Quit\n"
                + (message + "\n" if message else "")
            )
            if not maze.has_ft_pattern:
                footer += 'Notice: maze too small for the "42" pattern.\n'
            frame = screen + footer
            if tty:
                columns, rows = shutil.get_terminal_size((80, 24))
                text_lines = ANSI_RE.sub("", frame).splitlines()
                required_width = max(map(len, text_lines), default=0) + 1
                required_height = len(text_lines) + 2
                if columns < required_width or rows < required_height:
                    frame = (
                        f"Terminal too small: requires "
                        f"{required_width} columns "
                        f"x {required_height} rows; "
                        f"current {columns} x {rows}.\n"
                        "Enlarge terminal and press Enter (q to quit).\n"
                    )
            if tty:
                print("\033[2J\033[H", end="")
            print(frame, end="", flush=True)
            if not tty:
                return 0
            try:
                choice = input("Choice: ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                interrupted = True
                return 0
            if choice == "q":
                return 0
            if choice == "r":
                try:
                    maze.generate()
                    write_output(maze, maze.solve(), output_file)
                    message = "Maze regenerated and output file updated."
                except (ValueError, OSError) as exc:
                    message = f"Regeneration failed: {exc}"
            elif choice == "p":
                show_path = not show_path
                message = ""
            elif choice == "c":
                color_index = (color_index + 1) % len(color_names)
                message = ""
            elif choice == "":
                message = ""
            else:
                message = "Unknown command."
    finally:
        if alternate:
            print("\033[0m\033[?1049l", end="", flush=True)
        if interrupted:
            print("\nGoodbye.", flush=True)


class ConfigError(Exception):
    """Raised when the configuration file cannot be used."""


@dataclass(frozen=True)
class Config:
    """Configuration values converted to Python types.

    Config also decides which keys the file must and may contain.
    Build it from the output of parse_format_file with
    Config.check_value_file.

    Attributes:
        width: Maze width in cells.
        height: Maze height in cells.
        entry: Entry cell as (x, y).
        exit_pos: Exit cell as (x, y). Not named ``exit`` to avoid
            shadowing the builtin.
        output_file: Path of the output file.
        perfect: Whether the maze must be perfect, or False if
            PERFECT is not set.
        seed: Random seed, or None if SEED is not set.
    """

    REQUIRED_KEYS: ClassVar[tuple[str, ...]] = (
        "WIDTH",
        "HEIGHT",
        "ENTRY",
        "EXIT",
        "OUTPUT_FILE",
    )
    OPTIONAL_KEYS: ClassVar[tuple[str, ...]] = ("SEED", "PERFECT",)
    ALLOWED_KEYS: ClassVar[tuple[str, ...]] = REQUIRED_KEYS + OPTIONAL_KEYS

    width: int
    height: int
    entry: tuple[int, int]
    exit_pos: tuple[int, int]
    output_file: str
    perfect: bool = False
    seed: int | None = None

    @classmethod
    def check_value_file(
        cls, raw: dict[str, str], config_path: str
    ) -> "Config":
        """Check the set of keys and convert the raw values.

        Args:
            raw: Mapping returned by parse_format_file.
            config_path: Path of the configuration file, used to check
                that OUTPUT_FILE does not point to it.

        Returns:
            The parsed configuration.

        Raises:
            ConfigError: If a key is unknown or missing, a value
                cannot be converted to its type, or OUTPUT_FILE is not
                a .txt file or is the configuration file itself.
        """
        unknown = [key for key in raw if key not in cls.ALLOWED_KEYS]
        if unknown:
            raise ConfigError(f"unknown keys: {', '.join(unknown)}")
        missing = [key for key in cls.REQUIRED_KEYS if key not in raw]
        if missing:
            raise ConfigError(f"missing required keys: {', '.join(missing)}")
        out = raw["OUTPUT_FILE"]
        if os.path.splitext(out)[1] != ".txt":
            raise ConfigError("OUTPUT_FILE must have a .txt extension")
        if os.path.exists(out) and os.path.samefile(out, config_path):
            raise ConfigError("OUTPUT_FILE must not be the config file itself")
        seed = raw.get("SEED")
        perfect = raw.get("PERFECT")
        return cls(
            width=_parse_int("WIDTH", raw["WIDTH"]),
            height=_parse_int("HEIGHT", raw["HEIGHT"]),
            entry=_parse_coord("ENTRY", raw["ENTRY"]),
            exit_pos=_parse_coord("EXIT", raw["EXIT"]),
            output_file=out,
            perfect=(
                False if perfect is None else _parse_bool("PERFECT", perfect)
            ),
            seed=None if seed is None else _parse_int("SEED", seed),
        )


def validate_config(path: str) -> Config:
    """Read, check and convert the configuration file.

    Args:
        path: Path to the configuration file.

    Returns:
        The parsed configuration.

    Raises:
        ConfigError: If the file cannot be read or is invalid.
    """
    lines = try_open_config(path)
    raw = parse_format_file(lines)
    config = Config.check_value_file(raw, path)
    return config


def try_open_config(path: str) -> list[str]:
    """Read the configuration file and return its lines.

    Args:
        path: Path to the configuration file.

    Returns:
        The lines of the file.

    Raises:
        ConfigError: If the file cannot be opened or decoded.
    """
    try:
        with open(path, encoding="utf-8") as f:
            return f.readlines()
    except FileNotFoundError as e:
        raise ConfigError(f"file not found: {path}") from e
    except IsADirectoryError as e:
        raise ConfigError(f"is a directory: {path}") from e
    except PermissionError as e:
        raise ConfigError(f"permission denied: {path}") from e
    except UnicodeDecodeError as e:
        raise ConfigError(f"not a text file: {path}") from e
    except OSError as e:
        raise ConfigError(f"cannot read {path}") from e


def parse_format_file(lines: list[str]) -> dict[str, str]:
    """Check the KEY=VALUE format of each line.

    Empty lines and lines starting with '#' are skipped. Keys are
    upper-cased, so lower-case keys are accepted too. Which keys are
    allowed is checked by Config.check_value_file, not here.

    Args:
        lines: Lines of the configuration file.

    Returns:
        A mapping from upper-case keys to raw string values.

    Raises:
        ConfigError: If a line is malformed or a key appears twice.
    """
    raw: dict[str, str] = {}
    for num, line in enumerate(lines, start=1):
        text = line.strip()
        if not text or text.startswith("#"):
            continue
        key, sep, value = text.partition("=")
        key = key.strip().upper()
        value = value.strip()
        if not sep:
            raise ConfigError(f"line {num}: expected KEY=VALUE: {text!r}")
        if not key:
            raise ConfigError(f"line {num}: missing key: {text!r}")
        if not value:
            raise ConfigError(f"line {num}: missing value for {key}")
        if key in raw:
            raise ConfigError(f"line {num}: duplicate key {key}")
        raw[key] = value
    return raw


def _parse_int(key: str, value: str) -> int:
    """Convert the value of key to an int."""
    try:
        return int(value)
    except ValueError as e:
        raise ConfigError(f"{key}: expected an integer, got {value!r}") from e


def _parse_coord(key: str, value: str) -> tuple[int, int]:
    """Convert an "x,y" value of key to a tuple of two ints."""
    parts = value.split(",")
    if len(parts) != 2:
        raise ConfigError(f"{key}: expected x,y, got {value!r}")
    try:
        return int(parts[0]), int(parts[1])
    except ValueError as e:
        raise ConfigError(f"{key}: expected x,y, got {value!r}") from e


def _parse_bool(key: str, value: str) -> bool:
    """Convert a True/False value of key to a bool, ignoring case."""
    lowered = value.lower()
    if lowered == "true":
        return True
    if lowered == "false":
        return False
    raise ConfigError(f"{key}: expected True or False, got {value!r}")


def main() -> int:
    """Create, save and interactively display a maze, handling user errors."""
    if len(sys.argv) != 2:
        print("Usage: python3 a_maze_ing.py config.txt", file=sys.stderr)
        return 1
    try:
        config = validate_config(sys.argv[1])
        # Configのメンバを1つずつMazeに渡す。OUTPUT_FILEは迷路を作るのに
        # 使わないので渡さず、書き出すときにconfig.output_fileを使う。
        maze = Maze(
            config.width,
            config.height,
            entry=config.entry,
            exit_=config.exit_pos,
            perfect=config.perfect,
            seed=config.seed,
        )
    except ConfigError as e:
        print(f"ConfigError: {e}", file=sys.stderr)
        return 1
    except MazeError as e:
        print(f"MazeError: {e}", file=sys.stderr)
        return 1
    try:
        write_output(maze, maze.solve(), config.output_file)
        return run_viewer(maze, config.output_file)
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
