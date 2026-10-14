"""Exceptions that mazegen raises to its callers.

They are kept apart from maze.py because config_parse.py raises
ConfigError and maze.py imports config_parse.py: defining the
exceptions in maze.py would make the two files import each other.
"""


class MazeError(Exception):
    """Raised when a maze error occurs."""


class ConfigError(MazeError):
    """Raised when the configuration file cannot be used.

    It is a MazeError, so a caller that catches only MazeError also
    catches the errors of Maze.from_config.
    """
