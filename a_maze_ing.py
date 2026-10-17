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

import os
import sys
from dataclasses import dataclass
from typing import ClassVar

from mazegen import Maze, MazeError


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
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye.")
        return 0

    """Test to Check if Initialization Was Successful"""
    print(maze.grid)

    return 0


if __name__ == "__main__":
    sys.exit(main())
