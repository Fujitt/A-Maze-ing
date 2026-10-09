"""Generate perfect or playable mazes with a reusable generator class."""

# dequeは両端で要素を追加・削除できるコンテナで、接続確認のBFSに使う。
# appendで右端へ追加し、popleftで左端から取り出すと先入れ先出しになる。
# DFSではリスト変数stackの末尾をappendとpopで操作し、スタックとして使う。
# スタックは後入れ先出し、キューは先入れ先出しという操作の概念を指す。
from collections import deque
# 専用の乱数生成器により、他のコードの乱数状態と分離する。
import random
# JSON互換の辞書では値の型が混在するため、型注釈にAnyを使う。
from typing import Any

# 同じパッケージ内の探索関数を相対importする。
from .solver import (
    ALL_WALLS, COORDINATE_DIMENSIONS, DIRECTIONS as SOLVER_DIRECTIONS,
    EAST, PATTERN_CELL, SOUTH, solve,
)

# DIRECTIONSは4整数のタプルを要素に持つタプル。探索器の方向文字だけを除く。
DIRECTIONS: tuple[tuple[int, int, int, int], ...] = tuple(
    # 1方向の移動量と両側の壁だけを、4要素のタプルへまとめる。
    (dx, dy, wall, opposite)
    # 生成器では方向文字を使わないため、先頭要素を_で受けて除外する。
    for _, dx, dy, wall, opposite in SOLVER_DIRECTIONS
)
# 課題の制約と生成方針を表す定数。迷路寸法とは独立した値である。
MIN_LOOPS: int = 2
# 通常モードで許容する、追加開通可能な行き止まりの最大数。
MAX_REAL_DEAD_ENDS: int = 2
# 内部の壁がすべて開いた正方形を禁止する、その一辺のセル数。
FORBIDDEN_OPEN_SIZE: int = 3
# 生成し直して条件を満たす迷路を探す試行回数の上限。
MAX_GENERATION_ATTEMPTS: int = 64
# 42と外周の間に確保する通路の幅。
PATTERN_MARGIN: int = 1
# 図形定義のうち、この文字の位置だけを42の閉鎖セルとする。
PATTERN_MARKER: str = "#"
# PATTERNは行文字列のタプル。#を31で表し、.の位置は通路として残す。
PATTERN: tuple[str, ...] = (
    "#.#.###", "#.#...#", "###.###", "..#.#..", "..#.###",
)


# 公開クラス。先頭が_の属性・メソッドは内部用で、利用側から直接使わない。
class MazeGenerator:
    """Generate mazes independently of files, configuration and display.

    Args:
        width: Positive number of columns.
        height: Positive number of rows.
        entry: Entrance coordinates (x, y).
        exit: Different exit coordinates (x, y).
        perfect: True for a tree; False for a playable board.
        seed: Optional integer for repeatable generation sequences.

    Raises:
        ValueError: If parameters or the requested layout are unsupported.
    """

    # 任意の属性追加を防ぐ。内部属性への意図的なアクセスは禁止できない。
    __slots__ = (
        "_width", "_height", "_entry", "_exit", "_perfect", "_seed",
        "_rng", "_grid", "_blocked", "_solution", "_notices",
    )

    @property
    def notices(self) -> list[str]:
        """Return a copy of notices; direct assignment is not supported."""
        return self._notices.copy()

    # 引数を検証して設定を保持し、42の配置と生成準備を行う。
    def __init__(
        self, width: int, height: int, entry: tuple[int, int],
        exit: tuple[int, int], perfect: bool = False,
        seed: int | None = None,
    ) -> None:
        """Validate parameters and create an independent random generator."""
        # boolも整数扱いになるため、寸法には明示的に許可しない。
        for value in (width, height):
            # 整数でない値と、intの派生型であるboolを拒否する。
            if not isinstance(value, int) or isinstance(value, bool):
                # 寸法の型が不正なので、理由を添えて初期化を中断する。
                raise ValueError("Width and height must be integers.")
            # 列数・行数として使えない0以下の寸法かを調べる。
            if value <= 0:
                # 迷路の寸法には正の整数が必要だと通知する。
                raise ValueError("Width and height must be positive.")
        # 座標を検証し、範囲外で配列にアクセスすることを防ぐ。
        for name, position in (("entry", entry), ("exit", exit)):
            # 座標がタプルでない場合、または要素数がx,yの組でない場合を検出する。
            if (not isinstance(position, tuple)
                    or len(position) != COORDINATE_DIMENSIONS):
                # 入口・出口のどちらの座標形式が不正かを通知する。
                raise ValueError(f"{name} must be an (x, y) tuple.")
            # 座標を構成するxとyを、それぞれ同じ条件で検証する。
            for value in position:
                # 整数でない値と、intの派生型であるboolを拒否する。
                if not isinstance(value, int) or isinstance(value, bool):
                    # 座標に整数以外が含まれていることを通知する。
                    raise ValueError(f"{name} must contain integers.")
            # xは幅未満、yは高さ未満という配列の範囲に収まるか確認する。
            if not (0 <= position[0] < width and 0 <= position[1] < height):
                # 範囲外の座標を使って配列へアクセスする前に中断する。
                raise ValueError(f"{name} is outside the maze.")
        # 入口と出口が同じセルを指していないか確認する。
        if entry == exit:
            # 入口と出口が異なる必要があることを通知する。
            raise ValueError("entry and exit must be different.")
        # Python側のAPIでは文字列をboolへ自動変換しない。
        if not isinstance(perfect, bool):
            # 完全迷路の指定にはTrueかFalseが必要だと通知する。
            raise ValueError("perfect must be a bool.")
        # seedを省略した場合は許容し、指定された場合だけ型を調べる。
        if seed is not None:
            # seedに整数以外やboolが渡されていないか確認する。
            if not isinstance(seed, int) or isinstance(seed, bool):
                # seedの型が不正なので、使用可能な型を通知する。
                raise ValueError("seed must be an integer or None.")
        # 設定値は内部属性に保存し、公開APIからは変更させない。
        self._width: int = width
        # 生成時の行数をインスタンスに保存する。
        self._height: int = height
        # self._entryは整数2つの座標タプル(x, y)。探索と生成の入口を保存する。
        self._entry: tuple[int, int] = entry
        # self._exitも整数2つの座標タプル(x, y)。出口を保存する。
        self._exit: tuple[int, int] = exit
        # 完全迷路か、ループを持つ通常迷路かの指定を保存する。
        self._perfect: bool = perfect
        # 再現に使ったseedを内部設定として保持する。
        self._seed: int | None = seed
        # 同一seedの新規インスタンスは、同一の生成列を再現する。
        self._rng: random.Random = random.Random(seed)
        # 生成前は盤面がないため、整数の二次元リストを空で用意する。
        self._grid: list[list[int]] = []
        # self._blockedは座標タプルの集合(set)。42の座標を重複なく保持する。
        self._blocked: set[tuple[int, int]] = set()
        # まだ探索していない最短経路を、空文字列で初期化する。
        self._solution: str = ""
        # self._noticesは通知文字列のリスト(list)。呼出元が各通知を表示する。
        self._notices: list[str] = []
        # 入口・出口などを避けて、42の配置を決定する。
        self._choose_pattern()
        # 通路として使えるグラフ自体にループを2つ作れるか先に調べる。
        if not perfect and self._capacity() < MIN_LOOPS:
            # この条件では正しい迷路を返せないため、理由を添えて例外を送出する。
            raise ValueError(
                f"This size/layout cannot contain {MIN_LOOPS} loops.")

    # 指定座標が迷路内にあり、42ではないことを判定する。
    def _allowed(self, x: int, y: int) -> bool:
        """Return whether a coordinate is inside and outside the 42 cells."""
        # 迷路内にあり、かつ42に含まれない座標だけTrueを返す。
        return (0 <= x < self._width and 0 <= y < self._height
                and (x, y) not in self._blocked)

    # 迷路の寸法が奇数でも偶数でも使える、中央候補の座標を返す。
    def _centres(self) -> list[tuple[int, int]]:
        """Return central candidate cells."""
        # xsは中央候補の列番号を保持する整数リスト。奇数幅では同じ列が2回入る。
        xs: list[int] = [(self._width - 1) // 2, self._width // 2]
        # ysは中央候補の行番号を保持する整数リスト。奇数高さでは同じ行が2回入る。
        ys: list[int] = [(self._height - 1) // 2, self._height // 2]
        # centresは座標タプルのリスト。重複は追加前の条件で除く。
        centres: list[tuple[int, int]] = []
        # 中央の候補行を1つずつ取り出す。
        for y in ys:
            # 中央の候補列を取り出し、行との組合せを作る。
            for x in xs:
                # 奇数寸法で同じ中央座標が重複することを防ぐ。
                if (x, y) not in centres:
                    # まだ登録していない中央座標を末尾へ追加する。
                    centres.append((x, y))
        # 通常モードの中央通路の検証に使う候補座標を返す。
        return centres

    # 壁を開ける前に、42以外のセルをつなげられる配置か確認する。
    def _available_connected(self) -> bool:
        """Check connectivity before carving, excluding 42 cells."""
        # queueは座標タプルを格納するdeque。壁を無視したBFSの待ち行列に使う。
        queue: deque[tuple[int, int]] = deque([self._entry])
        # seenは訪問済み座標タプルの集合(set)。queueへの重複追加を防ぐ。
        seen: set[tuple[int, int]] = {self._entry}
        # deque型のqueueに探索待ちの座標が残っている間、BFSを続ける。
        while queue:
            # queueの左端から最も古い座標タプルを取り出し、整数xとyに分ける。
            x, y = queue.popleft()
            # 壁をまだ考慮しないため、4方向の移動量だけを取り出す。
            for dx, dy, _, _ in DIRECTIONS:
                # 選んだ方向へ1セル進んだ座標をタプルにまとめる。
                target: tuple[int, int] = (x + dx, y + dy)
                # *で座標をx,yへ展開し、通路にできる未訪問セルかを調べる。
                if self._allowed(*target) and target not in seen:
                    # 座標タプルtargetを集合seenに追加し、別方向からの重複訪問を防ぐ。
                    seen.add(target)
                    # 座標タプルtargetをdeque型のqueueの右端へ追加し、後で調べる。
                    queue.append(target)
        # 到達セル数が全セル数から42を除いた数と等しければ、全体は連結。
        return len(seen) == self._width * self._height - len(self._blocked)

    # 図形の実寸から配置候補を作り、入口・出口・通路を守って配置する。
    def _choose_pattern(self) -> None:
        """Place 42 with a margin, avoiding required corridor cells."""
        # 図形定義を検証し、幅・高さを実データから求める。
        if not PATTERN or not PATTERN[0]:
            # 図形または先頭行が空だと寸法を求められないため中断する。
            raise ValueError("PATTERN must be non-empty.")
        # 図形の行数を、配置に必要な高さとする。
        pattern_height: int = len(PATTERN)
        # 図形の先頭行の文字数を、配置に必要な幅とする。
        pattern_width: int = len(PATTERN[0])
        # anyは1つでも真なら真になるため、幅の異なる行を検出できる。
        if any(len(row) != pattern_width for row in PATTERN):
            # 図形は長方形として扱うため、行幅が不均一なら中断する。
            raise ValueError("PATTERN must be rectangular.")
        # どの行にも42のマークがない、空の図形を検出する。
        if not any(PATTERN_MARKER in row for row in PATTERN):
            # 閉鎖セルを1つも持たない図形定義を拒否する。
            raise ValueError("PATTERN must contain marked cells.")
        # 両側の通路を加え、必要な最小迷路寸法を計算する。
        minimum_width: int = pattern_width + PATTERN_MARGIN * 2
        # 図形の高さに上下両側の余白を加え、最小行数を求める。
        minimum_height: int = pattern_height + PATTERN_MARGIN * 2
        # 幅か高さのどちらかが不足していれば、42を配置しない。
        if self._width < minimum_width or self._height < minimum_height:
            # 42を省略した理由を、表示担当へ渡す通知リストに保存する。
            self._notices.append(
                "Error: maze too small for the 42 pattern; pattern omitted."
            )
            # この処理を終了し、呼出元へ戻る。
            return
        # 下側の余白を確保できる、図形上端の最後の行を求める。
        last_top: int = self._height - pattern_height - PATTERN_MARGIN
        # 右側の余白を確保できる、図形左端の最後の列を求める。
        last_left: int = self._width - pattern_width - PATTERN_MARGIN
        # candidatesは(距離, 上端, 左端)の3整数タプルを格納するリスト。
        candidates: list[tuple[int, int, int]] = []
        # 上側の余白から最後の配置可能行まで、図形の上端を動かす。
        for top in range(PATTERN_MARGIN, last_top + 1):
            # 左側の余白から最後の配置可能列まで、図形の左端を動かす。
            for left in range(PATTERN_MARGIN, last_left + 1):
                # 図形中心の位置も、図形の幅と高さから求める。
                distance: int = abs(left + pattern_width // 2
                                    - self._width // 2)
                # 上下方向の中心のずれを加え、中央に近い配置ほど小さい値にする。
                distance += abs(top + pattern_height // 2 - self._height // 2)
                # 距離を先頭にしたタプルを追加し、後の並べ替えに備える。
                candidates.append((distance, top, left))
        # タプルの距離・行・列の順で昇順に並べ、中央に近い候補を優先する。
        candidates.sort()
        # 距離はここでは使わず、候補の上端と左端を順に試す。
        for _, top, left in candidates:
            # 前の候補の42座標を残さないよう、集合を作り直す。
            self._blocked = set()
            # enumerateで図形内の行番号と行文字列を同時に取り出す。
            for y, row in enumerate(PATTERN):
                # 図形内の列番号と、その場所の文字を取り出す。
                for x, character in enumerate(row):
                    # 通路を表す文字を除き、42のマークの位置だけを登録する。
                    if character == PATTERN_MARKER:
                        # 図形内の相対座標に配置位置を足し、迷路上の座標へ変換する。
                        self._blocked.add((left + x, top + y))
            # 入口・出口のセルに42をかぶせない。
            if (self._entry in self._blocked
                    or self._exit in self._blocked):
                # この候補を採用せず、現在のループの次の候補へ進む。
                continue
            # 通常モードでは中央も通路でなければならない。
            if not self._perfect:
                # 中央候補のすべてが42で塞がれる配置を検出する。
                if not any(c not in self._blocked for c in self._centres()):
                    # この候補を採用せず、現在のループの次の候補へ進む。
                    continue
            # 図形によって通常セルが分断されない配置だけを採用する。
            if self._available_connected():
                # この処理を終了し、呼出元へ戻る。
                return
        # すべての候補が不適切なら、条件を守って配置できないことを通知する。
        raise ValueError("Cannot place 42 without blocking required cells.")

    # 通常セルをすべてつないだ場合に作れる独立ループ数の上限を求める。
    def _capacity(self) -> int:
        """Return the maximum cycle count of the available connected grid."""
        # 無向辺を東と南だけ数え、同じ辺を二重に数えない。
        edges: int = 0
        # 迷路内の各行を、上から順番に調べる。
        for y in range(self._height):
            # 現在の行にある各セルを、左から順番に調べる。
            for x in range(self._width):
                # この座標が42などの通路に使えない場所かを確認する。
                if not self._allowed(x, y):
                    # この候補を採用せず、現在のループの次の候補へ進む。
                    continue
                # 東と南だけを見ることで、隣接関係を両端から二重に数えない。
                for dx, dy in ((1, 0), (0, 1)):
                    # 隣接セルも通路に使える場合だけ、両者をつなぐ辺を数える。
                    if self._allowed(x + dx, y + dy):
                        # 通路にできる隣接関係を1本加算する。
                        edges += 1
        # 盤面の全セル数から42のセル数を引き、通路側の頂点数を求める。
        vertices: int = self._width * self._height - len(self._blocked)
        # 連結グラフの独立ループ数は辺数-頂点数+1。
        return edges - vertices + 1

    # 1つの共有壁について、隣接する両セルの壁ビットを同時に落とす。
    def _open(self, x: int, y: int, dx: int, dy: int,
              wall: int, opposite: int) -> None:
        """Open both representations of a shared wall."""
        # ~で指定ビットを反転し、&でその壁だけを落とす。
        self._grid[y][x] &= ~wall
        # 隣のセル側でも向かいの壁を落とし、共有する壁の情報を一致させる。
        self._grid[y + dy][x + dx] &= ~opposite

    # ランダムなDFSで、通常セル全体をつなぐループのない通路を作る。
    def _carve(self) -> None:
        """Create a spanning tree using iterative randomized DFS."""
        # 試行ごとに新しい行を作る。初期値15は未処理の全閉鎖セル。
        self._grid = []
        # 行番号自体は使わず、高さの回数だけ新しい行を作る。
        for _ in range(self._height):
            # 全方向に壁を持つセルを幅の数だけ並べ、新しい行として追加する。
            self._grid.append([ALL_WALLS] * self._width)
        # 配置済みの42座標を1つずつ取り出す。
        for x, y in self._blocked:
            # この位置を通常の未処理セルと区別できる42セル値にする。
            self._grid[y][x] = PATTERN_CELL
        # stackは座標タプルのリスト(list)。末尾を使う後入れ先出しのスタックにする。
        stack: list[tuple[int, int]] = [self._entry]
        # seenは訪問済み座標タプルの集合(set)。入口を登録し、再訪を防ぐ。
        seen: set[tuple[int, int]] = {self._entry}
        # リストstackが空でない間、DFSを続ける。集合seenは戻っても減らさない。
        while stack:
            # リストstackの末尾の座標タプルを削除せず参照し、整数xとyに分ける。
            x, y = stack[-1]
            # choicesは(dx, dy, wall, opposite)の4整数タプルを格納するリスト。
            choices: list[tuple[int, int, int, int]] = []
            # 4方向の移動量と、開通時に変更する両側の壁を取り出す。
            for dx, dy, wall, opposite in DIRECTIONS:
                # 同じ座標計算を繰り返さず、移動先のxとyに名前を付ける。
                nx, ny = x + dx, y + dy
                # 迷路内にあり、42ではない移動先だけを調べる。
                if self._allowed(nx, ny):
                    # 未訪問セルにだけ進むことで、DFSの段階ではループを作らない。
                    if (nx, ny) not in seen:
                        # この方向を、後で選択できる開通候補へ追加する。
                        choices.append((dx, dy, wall, opposite))
            # 候補がないときだけ戻る。通路は閉じ直さない。
            if not choices:
                # リストstackの末尾をpopで削除する。次の末尾が戻り先になる。
                stack.pop()
                # whileの先頭へ戻り、戻った位置から別の進行方向を探す。
                continue
            # 専用乱数器で候補を1つ選び、移動量と両側の壁へ分解する。
            dx, dy, wall, opposite = self._rng.choice(choices)
            # 現在のセルと隣接セルの共有壁を、両側から開く。
            self._open(x, y, dx, dy, wall, opposite)
            # 選んだ方向へ1セル進んだ座標をタプルにまとめる。
            target: tuple[int, int] = (x + dx, y + dy)
            # 座標タプルtargetを集合seenに追加し、別方向からの重複訪問を防ぐ。
            seen.add(target)
            # 座標タプルtargetをリストstackの末尾へ追加し、次の現在位置にする。
            stack.append(target)

    # 指定セルから移動できる方向の数を数える。
    def _degree(self, x: int, y: int) -> int:
        """Count passages incident to one non-pattern cell."""
        # このセルから出られる通路の本数を0から数え始める。
        degree: int = 0
        # 移動量や相手側の壁は使わず、自分側の壁ビットだけを取り出す。
        for _, _, wall, _ in DIRECTIONS:
            # ビット単位ANDが0なら、その方向の壁はなく通行できる。
            if not self._grid[y][x] & wall:
                # 開いている方向を1本加算する。
                degree += 1
        # このセルにつながる通路の本数を返す。
        return degree

    # 別の通路セルとの間にある、まだ閉じている壁を列挙する。
    def _closed_choices(self, x: int, y: int
                        ) -> list[tuple[int, int, int, int]]:
        """Return walls that separate this cell from another corridor cell."""
        # choicesは(dx, dy, wall, opposite)の4整数タプルを格納するリスト。
        choices: list[tuple[int, int, int, int]] = []
        # 4方向の移動量と、開通時に変更する両側の壁を取り出す。
        for dx, dy, wall, opposite in DIRECTIONS:
            # 通路セル同士の間に、まだ閉じた壁がある方向だけを候補にする。
            if self._allowed(x + dx, y + dy) and self._grid[y][x] & wall:
                # この方向を、後で選択できる開通候補へ追加する。
                choices.append((dx, dy, wall, opposite))
        # 呼出元で順序変更や開通可否の確認ができるよう、候補を返す。
        return choices

    # 変更した辺の近くに、禁止サイズの全開放領域があるか確認する。
    def _has_open_square(self, x: int, y: int, nx: int, ny: int) -> bool:
        """Detect a fully open square of FORBIDDEN_OPEN_SIZE near a wall."""
        # 開けた辺を含み得る範囲を、禁止領域の一辺の長さから求める。
        size: int = FORBIDDEN_OPEN_SIZE
        # 領域内の座標差は0から一辺の長さ-1までなので、末尾の差を求める。
        last_offset: int = size - 1
        # range内の式を分け、候補領域の最初の上端を盤面内に収める。
        first_top: int = max(0, min(y, ny) - last_offset)
        # 正方形全体が盤面内に収まる、最後の上端を求める。
        last_top: int = min(max(y, ny), self._height - size)
        # 横方向も同様に、候補領域の最初の左端を求める。
        first_left: int = max(0, min(x, nx) - last_offset)
        # 正方形全体が盤面内に収まる、最後の左端を求める。
        last_left: int = min(max(x, nx), self._width - size)
        # 変更した辺の近くにある候補領域の上端を、盤面内に限定して列挙する。
        for top in range(first_top, last_top + 1):
            # 同様に候補領域の左端を列挙し、盤面外への参照を防ぐ。
            for left in range(first_left, last_left + 1):
                # 内部の壁が見つかるまでは、この領域は全開放だと仮定する。
                opened: bool = True
                # 候補領域内の行を上端から下端まで調べる。
                for sy in range(top, top + size):
                    # 候補領域内の列を左端から右端まで調べる。
                    for sx in range(left, left + size):
                        # 右端以外の東壁を調べ、領域内の横方向の壁を確認する。
                        if (sx < left + last_offset
                                and self._grid[sy][sx] & EAST):
                            # 内部に壁があるので、この領域は全開放ではないと記録する。
                            opened = False
                        # 下端以外の南壁を調べ、領域内の縦方向の壁を確認する。
                        if (sy < top + last_offset
                                and self._grid[sy][sx] & SOUTH):
                            # 内部に壁があるので、この領域は全開放ではないと記録する。
                            opened = False
                # 全セルを調べても内部に壁がなかったか確認する。
                if opened:
                    # 禁止対象の全開放領域が見つかったため、Trueを返す。
                    return True
        # 調べた範囲に全開放領域がなかったため、Falseを返す。
        return False

    # 壁を試しに開き、禁止領域ができた場合だけ元へ戻す。
    def _try_open(self, x: int, y: int, dx: int, dy: int,
                  wall: int, opposite: int) -> bool:
        """Open a wall unless it creates a forbidden fully open square."""
        # 現在のセルと隣接セルの共有壁を、両側から開く。
        self._open(x, y, dx, dy, wall, opposite)
        # 今回の開通で、禁止された全開放領域ができたかを確認する。
        if self._has_open_square(x, y, x + dx, y + dy):
            # 不適切な開通は、両側のビットを戻して取り消す。
            self._grid[y][x] |= wall
            # 隣接セル側の壁もORで戻し、開通前の状態へ復元する。
            self._grid[y + dy][x + dx] |= opposite
            # 今回の壁は開けられなかったため、Falseを返す。
            return False
        # 制約を守って開通できたため、Trueを返す。
        return True

    # 行き止まりを減らし、通常モードで必要なループ数を確保する。
    def _braid(self) -> None:
        """Reduce dead ends and ensure at least two independent loops."""
        # cellsは通路セルの座標タプルを格納するリスト。後で順序を並べ替える。
        cells: list[tuple[int, int]] = []
        # 迷路内の各行を、上から順番に調べる。
        for y in range(self._height):
            # 現在の行にある各セルを、左から順番に調べる。
            for x in range(self._width):
                # 42を除いた、盤面内の通路セルかを確認する。
                if self._allowed(x, y):
                    # 通常セルの座標を処理対象へ追加する。
                    cells.append((x, y))
        # 同じ順序ばかりで壁を開けないよう、専用乱数器で並べ替える。
        self._rng.shuffle(cells)
        # 並べ替えられたセル一覧を順番に処理する。
        for x, y in cells:
            # 通路が1本だけの行き止まりでないセルを判別する。
            if self._degree(x, y) != 1:
                # この候補を採用せず、現在のループの次の候補へ進む。
                continue
            # choicesに4整数タプルのリストを受け取る。各要素は共有壁の開通候補。
            choices = self._closed_choices(x, y)
            # 開ける方向が偏らないよう、候補の順番をその場で並べ替える。
            self._rng.shuffle(choices)
            # 並べ替えた壁候補を順に試す。
            for dx, dy, wall, opposite in choices:
                # 禁止領域を作らずに壁を開けられたか確認する。
                if self._try_open(x, y, dx, dy, wall, opposite):
                    # 必要な処理ができたので、現在の候補を試すループを終了する。
                    break
        # DFSの木に壁を追加で開けるたび、独立ループが1つ増える。
        loops, _ = self._statistics()
        # 並べ替えられたセル一覧を順番に処理する。
        for x, y in cells:
            # 必要な独立ループ数に達したら、追加開通を終える。
            if loops >= MIN_LOOPS:
                # 必要な処理ができたので、現在の候補を試すループを終了する。
                break
            # choicesに4整数タプルのリストを受け取る。各要素は共有壁の開通候補。
            choices = self._closed_choices(x, y)
            # 開ける方向が偏らないよう、候補の順番をその場で並べ替える。
            self._rng.shuffle(choices)
            # 並べ替えた壁候補を順に試す。
            for dx, dy, wall, opposite in choices:
                # 禁止領域を作らずに壁を開けられたか確認する。
                if self._try_open(x, y, dx, dy, wall, opposite):
                    # 連結した盤面に辺を1本加えたため、独立ループ数を1増やす。
                    loops += 1
                    # 必要な処理ができたので、現在の候補を試すループを終了する。
                    break

    # 独立ループ数と、追加開通できる行き止まり数を数える。
    def _statistics(self) -> tuple[int, int]:
        """Return loop and real-dead-end counts as used by the analyzer."""
        # 各セルの通路数の合計を保持する。各辺は両端から2回数えられる。
        edges_twice: int = 0
        # 追加開通できる壁を持つ行き止まりの数を0から数える。
        real_dead_ends: int = 0
        # 迷路内の各行を、上から順番に調べる。
        for y in range(self._height):
            # 現在の行にある各セルを、左から順番に調べる。
            for x in range(self._width):
                # この座標が42などの通路に使えない場所かを確認する。
                if not self._allowed(x, y):
                    # この候補を採用せず、現在のループの次の候補へ進む。
                    continue
                # 現在のセルから出られる通路の本数を求める。
                degree: int = self._degree(x, y)
                # 現在のセルの通路数を、盤面全体の合計へ加える。
                edges_twice += degree
                # 外周と42だけに囲まれ、追加開通不能な行き止まりは除外。
                if degree == 1 and self._closed_choices(x, y):
                    # 追加開通できる行き止まりを1つ加算する。
                    real_dead_ends += 1
        # 盤面の全セル数から42のセル数を引き、通路側の頂点数を求める。
        vertices: int = self._width * self._height - len(self._blocked)
        # 通路数の合計を2で割って辺数を求め、独立ループ数と行き止まり数を返す。
        return edges_twice // 2 - vertices + 1, real_dead_ends

    # 生成結果を検証し、最短経路も保存する。
    def _validate_result(self) -> None:
        """Verify connectivity, walls, open areas and the selected mode."""
        # solveに座標・値域・外周・共有壁の整合性を検証させる。
        self._solution = solve(self.get_maze())
        # queueは座標タプルを格納するdeque。完成盤面のBFSの待ち行列に使う。
        queue: deque[tuple[int, int]] = deque([self._entry])
        # seenは訪問済み座標タプルの集合(set)。queueへの重複追加を防ぐ。
        seen: set[tuple[int, int]] = {self._entry}
        # deque型のqueueに探索待ちの座標が残っている間、BFSを続ける。
        while queue:
            # queueの左端から最も古い座標タプルを取り出し、整数xとyに分ける。
            x, y = queue.popleft()
            # 隣へ移動するために、移動量と現在セル側の壁を取り出す。
            for dx, dy, wall, _ in DIRECTIONS:
                # 指定方向の壁ビットが立っていれば、その方向へは進めない。
                if self._grid[y][x] & wall:
                    # この候補を採用せず、現在のループの次の候補へ進む。
                    continue
                # 選んだ方向へ1セル進んだ座標をタプルにまとめる。
                target: tuple[int, int] = (x + dx, y + dy)
                # 未訪問の移動先だけを探索対象へ追加する。
                if target not in seen:
                    # 座標タプルtargetを集合seenに追加し、別方向からの重複訪問を防ぐ。
                    seen.add(target)
                    # 座標タプルtargetをdeque型のqueueの右端へ追加し、後で調べる。
                    queue.append(target)
        # 入口からの到達数が通路セル総数と一致しない場合、分断がある。
        if len(seen) != self._width * self._height - len(self._blocked):
            # 入口から到達できない通路が残ったことを通知する。
            raise ValueError("Generated maze has disconnected corridors.")
        # 迷路内の各行を、上から順番に調べる。
        for y in range(self._height):
            # 現在の行にある各セルを、左から順番に調べる。
            for x in range(self._width):
                # 通常セル15が完成後に残ると孤立セルなので拒否する。
                if self._grid[y][x] == ALL_WALLS:
                    # 通常セルが全閉鎖のまま残った不完全な盤面を拒否する。
                    raise ValueError("Unprocessed cell remains.")
        # 各3x3候補は左上セルを指定して検査できる。
        for y in range(self._height - FORBIDDEN_OPEN_SIZE + 1):
            # 禁止サイズの正方形が収まる左端位置を、列方向に列挙する。
            for x in range(self._width - FORBIDDEN_OPEN_SIZE + 1):
                # この位置の近くに全開放の正方形があるか確認する。
                if self._has_open_square(x, y, x, y):
                    # この条件では正しい迷路を返せないため、理由を添えて例外を送出する。
                    raise ValueError(
                        f"Maze contains an open {FORBIDDEN_OPEN_SIZE}x"
                        f"{FORBIDDEN_OPEN_SIZE} area.")
        # 独立ループ数と、追加開通可能な行き止まり数を取得する。
        loops, dead_ends = self._statistics()
        # 完全迷路であるのにループが存在する矛盾を検出する。
        if self._perfect and loops != 0:
            # 完全迷路の条件を満たさないことを通知する。
            raise ValueError("Perfect maze contains a loop.")
        # ループを持つ通常モードだけに必要な追加処理へ進む。
        if not self._perfect:
            # ループ不足、または行き止まり過多で通常モードの条件を外れるか調べる。
            if loops < MIN_LOOPS or dead_ends > MAX_REAL_DEAD_ENDS:
                # この条件では正しい迷路を返せないため、理由を添えて例外を送出する。
                raise ValueError(
                    f"Need >={MIN_LOOPS} loops and "
                    f"<={MAX_REAL_DEAD_ENDS} real dead ends.")
            # cornersは座標タプルのリスト。左上・右上・左下・右下の4隅を保持する。
            corners: list[tuple[int, int]] = [
                (0, 0), (self._width - 1, 0),
                (0, self._height - 1), (self._width - 1, self._height - 1),
            ]
            # 4隅のうち1つでも入口から到達できないセルがあるか調べる。
            if any(c not in seen for c in corners):
                # すべての隅が通路として到達可能であるという条件違反を通知する。
                raise ValueError("A corner is not a reachable corridor.")
            # 中央候補に到達できるセルが1つもないことを検出する。
            if not any(c in seen for c in self._centres()):
                # 中央に到達可能な通路が必要であることを通知する。
                raise ValueError("The centre is not a reachable corridor.")

    def generate(self) -> dict[str, Any]:
        """Generate a maze and return an independent copy of its data.

        A failed generation preserves the last successful maze and solution.
        Before the first success, both getters raise ValueError.
        The random stream may advance even when generation fails.

        Raises:
            ValueError: If no valid maze can be generated.
        """
        # _carveは新しい盤面を作るため、直前の盤面への参照を退避できる。
        previous_grid = self._grid
        previous_solution = self._solution
        try:
            return self._generate()
        except Exception:
            # 未検証の盤面や古い経路を組み合わせて公開しない。
            self._grid = previous_grid
            self._solution = previous_solution
            raise

    # 設定に従って迷路を生成し、条件を満たす結果のコピーを返す。
    def _generate(self) -> dict[str, Any]:
        """Return a fresh validated maze, advancing the seeded random stream.

        Returns:
            Dictionary with entry/exit lists and a copied integer grid.
        Raises:
            ValueError: If no board is found within MAX_GENERATION_ATTEMPTS.
        """
        # 同じインスタンスでは乱数状態を進める。seedを毎回戻さない。
        for _ in range(MAX_GENERATION_ATTEMPTS):
            # 盤面を初期化し、ランダムな深さ優先探索で木状の通路を作る。
            self._carve()
            # ループを持つ通常モードだけに必要な追加処理へ進む。
            if not self._perfect:
                # 通常モードでは壁を追加で開き、行き止まりを減らしてループを作る。
                self._braid()
                # 独立ループ数と、追加開通可能な行き止まり数を取得する。
                loops, dead_ends = self._statistics()
                # 3x3制約により行き止まりを減らせなければ、別の木で再試行。
                if loops < MIN_LOOPS or dead_ends > MAX_REAL_DEAD_ENDS:
                    # 次の試行で盤面を初期化し、新しいDFSの通路から作り直す。
                    continue
            # 到達性・壁・開放領域・モード条件を確認し、最短経路を保存する。
            self._validate_result()
            # 検証に成功した盤面を、内部データと独立したコピーとして返す。
            return self.get_maze()
        # 満たせないときに不適合な盤面を返さず、明確なエラーにする。
        self._grid = []
        # 生成に失敗したので、以前の経路を有効な結果として残さない。
        self._solution = ""
        # この条件では正しい迷路を返せないため、理由を添えて例外を送出する。
        raise ValueError("No playable maze found; try another seed or size.")

    # 各行を複製した二次元リストを作り、入口・出口のリストと共に辞書へ入れて返す。
    def get_maze(self) -> dict[str, Any]:
        """Return copied maze data, protecting the internal grid."""
        # 生成結果がまだない、または直前の生成が失敗した状態か確認する。
        if not self._grid:
            # 先にgenerateを実行して、有効な盤面を作る必要があると通知する。
            raise ValueError("Call generate() before reading the maze.")
        # gridは整数の二次元リスト。各行をcopyしてself._gridと共有しない。
        grid: list[list[int]] = []
        # 内部盤面の各行を取り出す。
        for row in self._grid:
            # 行を複製して追加し、返した盤面の変更が内部へ波及しないようにする。
            grid.append(row.copy())
        # 座標をJSON互換のリストにし、複製済みの盤面と一緒に返す。
        return {"entry": list(self._entry), "exit": list(self._exit),
                "grid": grid}

    # 最後に成功した生成結果の最短経路を返す。
    def get_solution(self) -> str:
        """Return the shortest N/E/S/W path of the last generated maze."""
        # 生成・検証済みの最短経路が保存されているか確認する。
        if not self._solution:
            # 経路を読む前に生成を完了させる必要があることを通知する。
            raise ValueError("Call generate() before reading the solution.")
        # 最後に生成して検証した迷路の最短経路文字列を返す。
        return self._solution
