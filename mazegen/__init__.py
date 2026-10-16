"""Public API for the reusable maze generation and solving package."""

# 迷路クラスとその例外を公開する。config の読み込み・生成クラス・解く関数は
# 迷路クラスの中だけで使う。
# 先頭が_の内部属性・メソッドは直接利用しない。
from .errors import ConfigError, MazeError
from .maze import Maze

# __all__は公開名のリスト。import *の対象を指定し、属性アクセスは制限しない。
__all__ = ["Maze", "MazeError", "ConfigError"]
