"""Validate the shared maze structure and find a shortest path."""

# 標準ライブラリから、両端で追加・取り出しができるdequeを読み込む。
from collections import deque
# 型注釈で任意の型を表すAnyを読み込む。入力の検証自体は別途行う。
from typing import Any


# 値は課題のファイル形式で固定。変更可能な寸法とは分けて名前を付ける。
NORTH: int = 0b0001
# 下位から2番目のビットは東側の壁を表す。
EAST: int = 0b0010
# 下位から3番目のビットは南側の壁を表す。
SOUTH: int = 0b0100
# 下位から4番目のビットは西側の壁を表す。
WEST: int = 0b1000
# 全方向の壁を合わせ、通常セルの値域と出力時のマスクに共用する。
ALL_WALLS: int = NORTH | EAST | SOUTH | WEST
# 壁情報の上位ビットは42の識別専用。下位ビットは全閉鎖のまま。
PATTERN_FLAG: int = 0b10000
# 識別ビットと全方向の壁をORで合わせ、42のセル値31にする。
PATTERN_CELL: int = PATTERN_FLAG | ALL_WALLS
# この課題の座標は平面上のx,yの組である。
COORDINATE_DIMENSIONS: int = 2
# DIRECTIONSは5要素のタプルを並べたタプル。N/E/S/W順は同距離の優先順。
DIRECTIONS: tuple[tuple[str, int, int, int, int], ...] = (
    # 北へ進むとyが1減り、自分の北壁と隣の南壁が接する。
    ("N", 0, -1, NORTH, SOUTH),
    # 東へ進むとxが1増え、自分の東壁と隣の西壁が接する。
    ("E", 1, 0, EAST, WEST),
    # 南へ進むとyが1増え、自分の南壁と隣の北壁が接する。
    ("S", 0, 1, SOUTH, NORTH),
    # 西へ進むとxが1減り、自分の西壁と隣の東壁が接する。
    ("W", -1, 0, WEST, EAST),
)


# JSON読込直後は値の型が混在するため、入力だけAnyを使う。
# 内容を検証した後は、座標・迷路・探索用の変数に具体的な型を付ける。
# 今回の課題ではdocstringが必須のため、関数の説明として追加する。
# 文字列キーの辞書を受け取り、N/E/S/Wからなる経路文字列を返す。
def solve(data: dict[str, Any]) -> str:
    """Return a shortest maze path using N, E, S and W.

    Args:
        data: Decoded JSON with entry/exit [x, y] and integer grid[y][x].

    Returns:
        A shortest path, choosing N, E, S, W order to break ties.

    Raises:
        ValueError: If input is invalid or the exit cannot be reached.
    """
    # 入力が辞書か確認する。型注釈だけでは実行時の型は制限されない。
    if not isinstance(data, dict):
        # 辞書でなければ処理を中断し、呼出元に入力エラーを知らせる。
        raise ValueError("Maze data must be a dictionary.")
    # 必須の3つのキーを順番に調べる。
    for key in ("entry", "exit", "grid"):
        # 現在調べているキーが辞書に存在しないか確認する。
        if key not in data:
            # f文字列に不足したキー名を埋め込み、原因を通知する。
            raise ValueError(f"Missing key: {key}")

    # 迷路を取り出す。想定する型は、整数の行リストを並べたリスト。
    grid: list[list[int]] = data["grid"]
    # リスト以外、または空リストなら迷路として扱えない。
    if not isinstance(grid, list) or not grid:
        # 行を1つ以上含むリストが必要だと通知する。
        raise ValueError("grid must be a non-empty list of rows.")
    # 先頭の行がリストで、少なくとも1セルあることを確認する。
    if not isinstance(grid[0], list) or not grid[0]:
        # 先頭行の形式が不正、または空であることを通知する。
        raise ValueError("Each row must be a non-empty list.")
    # 行の個数を迷路の高さとする。
    height: int = len(grid)
    # 先頭行のセル数を迷路の幅とする。
    width: int = len(grid[0])
    # 各行を取り出し、形とセルの値を調べる。
    for row in grid:
        # 行がリストでない場合や、先頭行と幅が違う場合を検出する。
        if not isinstance(row, list) or len(row) != width:
            # すべての行の幅が等しい長方形でなければエラーにする。
            raise ValueError("grid must be rectangular.")
        # その行の各セルについて、壁を表す整数を取り出す。
        for walls in row:
            # boolはintの派生型なので、整数の確認とは別に明示的に除外する。
            if not isinstance(walls, int) or isinstance(walls, bool):
                # セルの値には整数が必要だと通知する。
                raise ValueError("Wall values must be integers.")
            # 長い条件を分け、通常セルの値域に収まるかを名前で示す。
            is_normal_cell: bool = 0 <= walls <= ALL_WALLS
            # 通常セルでなく、42の識別値でもない値を拒否する。
            if not is_normal_cell and walls != PATTERN_CELL:
                # 未定義の16〜30などはエラーにする。
                raise ValueError("Wall values must be 0..15 or 31.")

    # 入口と出口の座標を、それぞれ同じ手順で検証する。
    for key in ("entry", "exit"):
        # 現在のキーに対応する座標を取り出す。
        position = data[key]
        # 座標が、xとyの2要素を持つリストであることを確認する。
        if (not isinstance(position, list)
                or len(position) != COORDINATE_DIMENSIONS):
            # 入口・出口のどちらの座標形式が不正か通知する。
            raise ValueError(f"{key} must be [x, y].")
        # x座標とy座標を1つずつ検証する。
        for value in position:
            # 座標には整数だけを許可し、TrueとFalseは除外する。
            if not isinstance(value, int) or isinstance(value, bool):
                # 対象の座標に整数以外が含まれていることを通知する。
                raise ValueError(f"{key} coordinates must be integers.")
        # xが0〜幅-1、yが0〜高さ-1に収まっているか確認する。
        if not (0 <= position[0] < width and 0 <= position[1] < height):
            # 範囲外の入口または出口をエラーにする。
            raise ValueError(f"{key} is outside the maze.")

    # リストは辞書のキーにできないため、座標はタプルに変換する。
    # 入口のxとyを、変更できない2整数のタプルにまとめる。
    entry: tuple[int, int] = (data["entry"][0], data["entry"][1])
    # 出口も同じ(x, y)形式にそろえる。
    exit_cell: tuple[int, int] = (data["exit"][0], data["exit"][1])
    # 入口と出口が同じ座標になっていないか確認する。
    if entry == exit_cell:
        # 入口と出口は異なるセルとする仕様に合わせ、エラーにする。
        raise ValueError("entry and exit must be different.")

    # 探索前に外周と共有壁を確認し、不整合を経路なしと混同しない。
    # 行番号yを0から高さ-1まで順番に調べる。
    for y in range(height):
        # 各行について、列番号xを0から幅-1まで順番に調べる。
        for x in range(width):
            # 各方向の5要素を、それぞれの変数に展開して取り出す。
            for direction, dx, dy, wall, opposite in DIRECTIONS:
                # その方向へ1セル移動した場合のx座標を求める。
                nx: int = x + dx
                # その方向へ1セル移動した場合のy座標を求める。
                ny: int = y + dy
                # &はビット単位のAND。指定方向の壁だけを取り出す。
                # 指定ビットが立っていればTrue（壁あり）、0ならFalse。
                closed: bool = bool(grid[y][x] & wall)
                # 移動先が迷路の外に出ていないか確認する。
                if not (0 <= nx < width and 0 <= ny < height):
                    # 外側へ向かう方向なのに壁がない場合を検出する。
                    if not closed:
                        # 迷路の外周に開口部があるためエラーにする。
                        raise ValueError("The outer border must be closed.")
                # 内側なら、自分の壁と隣のセルの向かい側の壁を比較する。
                elif closed != bool(grid[ny][nx] & opposite):
                    # 同じ境界の壁の有無が食い違っているためエラーにする。
                    raise ValueError("Neighbouring walls do not match.")

    # deque（デック）はdouble-ended queueの略で、両端を操作できる。
    # deque自体は先入れ先出し専用ではなく、使うメソッドで順序が決まる。
    # 今回はappend()で右端に追加し、popleft()で左端から取り出す。
    # この組合せにより、先に入れた座標から処理する先入れ先出しになる。
    # 例：A、Bの順にappendすると、popleftではA、次にBが返される。
    # popleft()は返すだけでなく、その要素をdequeから取り除く。
    # list.pop(0)は後続要素をずらすため、要素数に比例する時間がかかる。
    # dequeのappend()とpopleft()は、概ね一定時間O(1)で処理できる。
    # pop()で右端から取り出すと後入れ先出しになり、今回のBFSにならない。
    # BFS（幅優先探索）は、入口から0手、1手、2手…の順にセルを調べる。
    # すべての移動が1手なので、初めて発見した時点の経路が最短になる。
    # 同じセルを追加し直さないことで、この最短経路の記録を維持する。
    # deque([entry])は、入口の座標タプルを1要素として入れる書き方。
    # deque(entry)ではxとyが別々の要素になるため、リストで包んでいる。
    # deque[tuple[int, int]]は「2整数の座標タプルを格納する」という型。
    # queueは座標タプルを格納するdeque型の変数。BFSの待ち行列として使う。
    queue: deque[tuple[int, int]] = deque([entry])
    # 座標ごとに「直前の座標」と「ここに来た方向」を記録する。
    # 経路全体を毎回コピーせず、到着後に逆向きにたどって復元する。
    # previousは座標タプル同士を対応づける辞書(dict)。入口も訪問済みにする。
    # キーが到達先、値がその直前の座標。キーの存在で訪問済みかも判定する。
    previous: dict[tuple[int, int], tuple[int, int]] = {entry: entry}
    # movesは座標タプルをキー、進んだ方向文字を値とする辞書(dict)。
    moves: dict[tuple[int, int], str] = {}

    # deque型のqueueが空でない間だけ繰り返す。空のdequeは偽になる。
    while queue:
        # queueの左端から座標タプルを取り出し、変数currentに保存する。
        current: tuple[int, int] = queue.popleft()
        # 取り出したセルが出口なら、経路の復元を始める。
        if current == exit_cell:
            # pathは方向文字列を格納するリスト(list)。戻り値のstrとは型が異なる。
            path: list[str] = []
            # 出口から入口へ戻りながら、入口に達するまで繰り返す。
            while current != entry:
                # 辞書movesから方向文字を取り出し、リストpathの末尾に追加する。
                path.append(moves[current])
                # 現在位置を、そのセルに来る直前のセルへ戻す。
                current = previous[current]
            # 出口側から集めた方向を、入口から進む順番に並べ直す。
            path.reverse()
            # 区切り文字なしで方向を連結し、呼出元へ返して関数を終える。
            return "".join(path)

        # 現在の座標タプルから、xとyを取り出す。
        x, y = current
        # 各方向の5要素を、それぞれの変数に展開して取り出す。
        for direction, dx, dy, wall, opposite in DIRECTIONS:
            # 現在のセルの指定方向に壁があるか、ビット単位のANDで調べる。
            if grid[y][x] & wall:
                # この方向の処理を打ち切り、forで次の方向へ進む。
                continue
            # 壁がない方向へ進んだ先のx座標を計算する。
            nx = x + dx
            # 壁がない方向へ進んだ先のy座標を計算する。
            ny = y + dy
            # 移動先が迷路の外に出ていないか確認する。
            if not (0 <= nx < width and 0 <= ny < height):
                # この方向の処理を打ち切り、forで次の方向へ進む。
                continue
            # 移動先を辞書のキーに使える座標タプルにする。
            next_cell: tuple[int, int] = (nx, ny)
            # queueへ追加する前に辞書previousへ記録し、重複追加を防ぐ。
            # 辞書previousのキーにnext_cellがあれば、すでに発見済み。
            if next_cell in previous:
                # この方向の処理を打ち切り、forで次の方向へ進む。
                continue
            # 移動先に来る直前のセルを記録する。訪問済みの印にもなる。
            previous[next_cell] = current
            # 現在位置から移動先へ進む方向文字を記録する。
            moves[next_cell] = direction
            # 座標タプルnext_cellをqueueの右端へ追加し、先に発見したセルの後で調べる。
            queue.append(next_cell)

    # 失敗を空文字で返さず、呼出元がexceptで処理できるようにする。
    # deque型のqueueが空になるまで探しても出口がなかったため通知する。
    raise ValueError("No path exists from entry to exit.")
