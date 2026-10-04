"""Read and validate the A-Maze-ing configuration file.

This module lives outside the mazegen package, so the reusable
generator does not need to know anything about the config format.

Pipeline (nothing is caught inside it; the caller catches ConfigError):
    try_open_config:   path      -> list[str]       (I/O errors)
    parse_format_file: list[str] -> dict[str, str]  (KEY=VALUE format, keys)
    check_value_file:  dict      -> Config          (types)

Whether the values make a valid maze (positive size, ENTRY/EXIT inside
the grid, ENTRY != EXIT) is checked by MazeGenerator, not here.
"""

from dataclasses import dataclass

REQUIRED_KEYS: tuple[str, ...] = (
    "WIDTH",
    "HEIGHT",
    "ENTRY",
    "EXIT",
    "OUTPUT_FILE",
    "PERFECT",
)
OPTIONAL_KEYS: tuple[str, ...] = ("SEED",)
ALLOWED_KEYS: tuple[str, ...] = REQUIRED_KEYS + OPTIONAL_KEYS


class ConfigError(Exception):
    """Raised when the configuration file cannot be used."""


@dataclass(frozen=True)
class Config:
    """Configuration values converted to Python types.

    Attributes:
        width: Maze width in cells.
        height: Maze height in cells.
        entry: Entry cell as (x, y).
        exit_pos: Exit cell as (x, y). Not named ``exit`` to avoid
            shadowing the builtin.
        output_file: Path of the output file.
        perfect: Whether the maze must be perfect.
        seed: Random seed, or None if SEED is not set.
    """

    width: int
    height: int
    entry: tuple[int, int]
    exit_pos: tuple[int, int]
    output_file: str
    perfect: bool
    seed: int | None = None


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
    config = check_value_file(raw)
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
    """Check the KEY=VALUE format of each line and the set of keys.

    Empty lines and lines starting with '#' are skipped. Keys are
    upper-cased, so lower-case keys are accepted too.

    Args:
        lines: Lines of the configuration file.

    Returns:
        A mapping from upper-case keys to raw string values.

    Raises:
        ConfigError: If a line is malformed, a key is unknown or
            appears twice, or a required key is missing.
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
        if key not in ALLOWED_KEYS:
            raise ConfigError(f"line {num}: unknown key {key}")
        if key in raw:
            raise ConfigError(f"line {num}: duplicate key {key}")
        raw[key] = value
    missing = [key for key in REQUIRED_KEYS if key not in raw]
    if missing:
        raise ConfigError(f"missing required keys: {', '.join(missing)}")
    return raw
