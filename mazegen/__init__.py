"""Public API for the reusable maze generation and solving package."""

# 生成クラスを公開する。先頭が_の内部属性・メソッドは直接利用しない。
from .generator import MazeGenerator
# 最短経路は生成クラスと独立した関数として公開する。
from .solver import solve

# __all__は公開名のリスト。import *の対象を指定し、属性アクセスは制限しない。
__all__ = ["MazeGenerator", "solve"]
