"""Read configuration, run the maze application, display and save mazes."""

# 表示内容を独立して保持するため、入力を複製する。
from copy import deepcopy
# dataclassで設定値の初期化処理などを生成し、frozen=Trueで代入を禁止する。
from dataclasses import dataclass
# 端末環境に合わせてANSI制御の使用を決める。
import os
# 実行時の引数・標準出力・標準エラー出力を扱う。
import sys
# ANSIの色指定を除いて表示幅を数える。
import re
# 端末の幅・高さを取得し、画面外へのスクロールを防ぐ。
import shutil
# Callableは受け取る関数の型、ClassVarはクラス共通の属性の型を示す。
from typing import Any, Callable, ClassVar

# 迷路の検証と最短経路の算出は、既存の関数に任せる。
try:
    # 公開APIから生成クラスと最短経路を求める関数を読み込む。
    from mazegen import MazeGenerator, solve
    # 壁情報と方向はパッケージ側の定義を共用する。
    from mazegen.solver import (
        ALL_WALLS, COORDINATE_DIMENSIONS, DIRECTIONS,
        EAST, NORTH, PATTERN_CELL, SOUTH, WEST,
    )
except ImportError:
    # 未インストールの場合も、トレースバックではなく導入手順を通知する。
    print("Error: run 'make install' in a virtual environment first.",
          file=sys.stderr)
    # 導入不足を終了コード1で呼出元へ知らせる。
    raise SystemExit(1)

# WALL_COLORSは色名とANSI番号の文字列を対応させる辞書(dict)。
WALL_COLORS: dict[str, str] = {
    "white": "37", "cyan": "36", "yellow": "33", "magenta": "35",
}
# STEPSは方向文字をキー、(dx, dy, wall, opposite)のタプルを値とする辞書。
STEPS: dict[str, tuple[int, int, int, int]] = {
    direction: (dx, dy, wall, opposite)
    for direction, dx, dy, wall, opposite in DIRECTIONS
}
# 表示を変えるときは、この内部寸法を調整する（いずれも正の整数）。
CELL_INNER_WIDTH: int = 3
# 壁を除くセル内部の高さを、文字の行数で指定する。
CELL_INNER_HEIGHT: int = 1
# 入力文字とEnterのために確保する画面の余白。
INPUT_COLUMN_RESERVE: int = 8
# Enterによる改行に備えて最下部に空ける行数。
INPUT_ROW_RESERVE: int = 1
# ANSIの制御番号は端末の規格値なので、用途を表す名前で定義する。
ANSI_CLEAR: str = "\033[2J\033[H"
# 文字色などの装飾を端末の既定値へ戻す。
ANSI_RESET: str = "\033[0m"
# 通常画面を保存したまま、一時的な別画面へ切り替える。
ANSI_ENTER_SCREEN: str = "\033[?1049h"
# 一時画面を閉じ、起動前の通常画面へ戻す。
ANSI_LEAVE_SCREEN: str = "\033[?1049l"


# frozen=Trueで初期化後の属性代入を禁止し、型変換済みの設定を保持する。
@dataclass(frozen=True)
class Config:
    """Configuration values converted to Python types.

    Config decides which keys the file must and may contain.
    Build it from parse_format_file with Config.check_value_file.
    Direct construction does not validate values; use the factory for files.

    Attributes:
        width: Maze width in cells.
        height: Maze height in cells.
        entry: Entry cell as (x, y).
        exit_pos: Exit cell as (x, y), avoiding the builtin name exit.
        output_file: Path of the output file.
        perfect: Whether the maze must be perfect.
        seed: Random seed, or None if SEED is not set.
    """

    # ClassVarはクラス共通の定義。dataclassの初期化引数には含めない。
    # REQUIRED_KEYSは必須キー名の文字列タプル。
    REQUIRED_KEYS: ClassVar[tuple[str, ...]] = (
        "WIDTH", "HEIGHT", "ENTRY", "EXIT", "OUTPUT_FILE", "PERFECT",
    )
    # OPTIONAL_KEYSは省略できるキー名の文字列タプル。
    OPTIONAL_KEYS: ClassVar[tuple[str, ...]] = ("SEED",)
    # 必須と任意のタプルを連結して、許可するキー名をまとめる。
    ALLOWED_KEYS: ClassVar[tuple[str, ...]] = REQUIRED_KEYS + OPTIONAL_KEYS

    # 幅を変換済みの整数として保持する。
    width: int
    # 高さも変換済みの整数として保持する。
    height: int
    # 入口は整数2つのタプル。リストと違い要素を書き換えられない。
    entry: tuple[int, int]
    # 出口も整数2つのタプル。組み込み名exitと区別してexit_posとする。
    exit_pos: tuple[int, int]
    # 出力先のパスを文字列として保持する。
    output_file: str
    # 完全迷路かどうかを文字列ではなくboolとして保持する。
    perfect: bool
    # SEEDを省略した場合はNone、指定時は整数を保持する。
    seed: int | None = None

    # classmethodで、インスタンスを作る前にConfigから呼び出せるようにする。
    @classmethod
    def check_value_file(cls, values: dict[str, str]) -> "Config":
        """Validate parsed strings and build a typed immutable configuration.

        Args:
            values: Normalized key/value strings from parse_format_file.
        Raises:
            ValueError: If keys, values or coordinates are invalid.
        """
        # valuesは読込直後の文字列辞書。Configの作成後は利用側へ渡さない。
        for key in values:
            # Configで定義されていない設定キーを拒否する。
            if key not in cls.ALLOWED_KEYS:
                # 未知のキー名を通知する。
                raise ValueError(f"Unknown key: {key}")
            # 直接このメソッドへ渡した辞書でも空の値を拒否する。
            if not values[key].strip():
                # 値が指定されていないキーを通知する。
                raise ValueError(f"Empty value for {key}.")
        # クラスに定義した必須キーを順に確認する。
        for key in cls.REQUIRED_KEYS:
            # 必須項目の不足を辞書参照前に検出する。
            if key not in values:
                # 不足したキーを明示して処理を中断する。
                raise ValueError(f"Missing key: {key}")
        # 寸法を整数へ変換し、変換失敗を設定エラーとして扱う。
        try:
            # 幅を整数へ変換する。
            width: int = int(values["WIDTH"])
            # 高さを整数へ変換する。
            height: int = int(values["HEIGHT"])
        # 幅か高さを整数として解釈できない場合を扱う。
        except ValueError as error:
            # 元の例外を保持し、設定項目のエラーを通知する。
            raise ValueError("WIDTH and HEIGHT must be integers.") from error
        # 配列の寸法に使えない0以下の値を拒否する。
        if width <= 0 or height <= 0:
            # 正の整数が必要なことを通知する。
            raise ValueError("Width and height must be positive.")
        # bool('False')はTrueになるので、文字列を明示的に比較する。
        mode: str = values["PERFECT"].strip().lower()
        # 許可した2種類以外の文字列を拒否する。
        if mode not in ("true", "false"):
            # 使用可能な値を通知する。
            raise ValueError("PERFECT must be True or False.")
        # 省略時のseedをNoneで初期化する。
        seed: int | None = None
        # 任意項目がある場合だけ整数への変換を行う。
        if "SEED" in values:
            # 変換に失敗した場合に設定項目名を添えられるようにする。
            try:
                # 指定されたseedを整数へ変換する。
                seed = int(values["SEED"])
            # 整数に変換できなかった場合を扱う。
            except ValueError as error:
                # 原因を保持してSEEDの型エラーを通知する。
                raise ValueError("SEED must be an integer.") from error
        # 入口の文字列を整数2つの座標タプルへ変換する。
        entry: tuple[int, int] = parse_coordinate(values["ENTRY"], "ENTRY")
        # 出口も同じ座標タプルへ変換する。
        exit_pos: tuple[int, int] = parse_coordinate(values["EXIT"], "EXIT")
        # 入口・出口それぞれの名前と座標タプルを取り出す。
        for name, position in (("entry", entry), ("exit", exit_pos)):
            # 座標が迷路の幅と高さの範囲内にあるか調べる。
            if not (0 <= position[0] < width and 0 <= position[1] < height):
                # 範囲外の座標を通知する。
                raise ValueError(f"{name} is outside the maze.")
        # 入口と出口が同じ座標でないか調べる。
        if entry == exit_pos:
            # 異なるセルを指定する必要があることを通知する。
            raise ValueError("entry and exit must be different.")
        # clsは呼出元クラス。キーワード引数で各フィールドとの対応を明示する。
        return cls(
            width=width, height=height, entry=entry, exit_pos=exit_pos,
            output_file=values["OUTPUT_FILE"].strip(),
            perfect=mode == "true", seed=seed,
        )


# 描画で共用するセル間隔と中心の位置を計算する。
def cell_layout() -> tuple[int, int, int, int]:
    """Return cell strides and centre offsets from the inner dimensions."""
    # 描画と経路で同じ計算を使い、寸法変更時のずれを防ぐ。
    for value in (CELL_INNER_WIDTH, CELL_INNER_HEIGHT):
        # 整数以外・bool・0以下を寸法として受け付けない。
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            # 不正な寸法では描画せず、設定の修正を求める。
            raise ValueError("Cell display dimensions must be positive ints.")
    # 隣のセルと共有する境界1文字（1行）を足す。
    step_x, step_y = CELL_INNER_WIDTH + 1, CELL_INNER_HEIGHT + 1
    # 内部の中央へ丸める。偶数幅の場合も内部の座標になる。
    return step_x, step_y, step_x // 2, step_y // 2


# 経路文字列を検証し、通過するセルの座標列に変換する。
def trace_path(data: dict[str, Any], path: str) -> list[tuple[int, int]]:
    """Return cell coordinates of a valid path through a validated maze.

    Args:
        data: Maze already validated by solve().
        path: Directions from entry to exit.
    Returns:
        Coordinates including entry and exit.
    Raises:
        ValueError: If the path crosses a wall or does not reach the exit.
    """
    # gridは整数の二次元リスト。辞書dataのgridキーから取り出す。
    grid: list[list[int]] = data["grid"]
    # 入力リストを書き換えず、整数を別変数へ取り出す。
    x, y = data["entry"]
    # cellsは座標タプルのリスト。入口から通過する順に保存する。
    cells: list[tuple[int, int]] = [(x, y)]
    # N/E/S/Wを1文字ずつ処理する。
    for direction in path:
        # 未知の文字を辞書で参照する前に拒否する。
        if direction not in STEPS:
            # 解釈できない方向文字が含まれていることを通知する。
            raise ValueError("Path must contain only N, E, S and W.")
        # 方向に対応する移動量と壁の値を取り出す。
        dx, dy, wall, opposite = STEPS[direction]
        # 移動先の座標を求める。
        nx, ny = x + dx, y + dy
        # 配列へアクセスする前に、移動先が内側か確認する。
        if not (0 <= ny < len(grid) and 0 <= nx < len(grid[0])):
            # 迷路の外へ進む経路を拒否する。
            raise ValueError("Path leaves the maze.")
        # 両側の壁を調べ、壁を通り抜ける経路を拒否する。
        if grid[y][x] & wall or grid[ny][nx] & opposite:
            # 共有壁が閉じている方向へ進む経路を拒否する。
            raise ValueError("Path crosses a wall.")
        # 現在位置を移動先に更新する。
        x, y = nx, ny
        # このセルを経路末尾に追加する。
        cells.append((x, y))
    # 最後の位置が出口でなければ、途中までの経路なので拒否する。
    if [x, y] != data["exit"]:
        # 経路の終点が指定された出口と異なることを通知する。
        raise ValueError("Path does not end at the exit.")
    # 描画で利用する座標列を返す。
    return cells


# 壁情報を、文字を書き込める二次元の描画用リストに変換する。
def build_canvas(grid: list[list[int]]) -> list[list[str]]:
    """Build an ASCII wall canvas from a validated integer grid."""
    # 内部寸法から境界間の間隔を求め、最後の外周分を足す。
    step_x, step_y, _, _ = cell_layout()
    # 全セルの横幅に右端の外壁1文字を加える。
    width: int = len(grid[0]) * step_x + 1
    # canvasは1文字の文字列を並べた行リストを格納する二次元リスト。
    canvas: list[list[str]] = []
    # 全セルの高さと最下部の外壁を合わせた行数だけ繰り返す。
    for _ in range(len(grid) * step_y + 1):
        # 各行を別のリストで作り、ある行の変更が他の行へ及ばないようにする。
        canvas.append([" "] * width)
    # 壁と42の内部は、各セルの寸法いっぱいに描画する。
    for y, row in enumerate(grid):
        # 列番号と壁情報を同時に取り出す。
        for x, cell in enumerate(row):
            # セル左上の境界を描画用リスト上の座標へ変換する。
            left, top = x * step_x, y * step_y
            # 四隅は共有境界の交点。
            for dy in (0, step_y):
                # 左側と右側の境界の位置を順に選ぶ。
                for dx in (0, step_x):
                    # 上下・左右の組合せで得た四隅に交点を描く。
                    canvas[top + dy][left + dx] = "+"
            # 北壁と南壁を内部幅の分だけ描く。
            for dx in range(1, step_x):
                # 北方向の壁ビットが立っているか調べる。
                if cell & NORTH:
                    # 上側の境界に横壁を1文字描く。
                    canvas[top][left + dx] = "-"
                # 南方向の壁ビットが立っているか調べる。
                if cell & SOUTH:
                    # 下側の境界に横壁を1文字描く。
                    canvas[top + step_y][left + dx] = "-"
            # 縦壁と42は、内部の全行に描く。
            for dy in range(1, step_y):
                # 西方向の壁ビットが立っているか調べる。
                if cell & WEST:
                    # 左側の境界に縦壁を1文字描く。
                    canvas[top + dy][left] = "|"
                # 東方向の壁ビットが立っているか調べる。
                if cell & EAST:
                    # 右側の境界に縦壁を1文字描く。
                    canvas[top + dy][left + step_x] = "|"
                # 通常セルとは別に、42を構成する閉鎖セルか調べる。
                if cell == PATTERN_CELL:
                    # 壁を除いた内部の全列を順に選ぶ。
                    for dx in range(1, step_x):
                        # 42のセル内部を#で埋める。
                        canvas[top + dy][left + dx] = "#"
    # 経路や入口・出口を重ねられる状態の盤面を返す。
    return canvas


# 検証済みの壁・経路・目印をまとめて表示文字列にする。
def render_maze(
    data: dict[str, Any], path: str, show_path: bool = True,
    wall_color: str = "white", use_color: bool = False,
) -> str:
    """Return an ASCII maze with optional ANSI wall colours and shortest path.

    Args:
        data: Dictionary with entry, exit and integer grid (0..15 or 31).
        path: A valid shortest N/E/S/W path; ties are accepted.
        show_path: Whether to draw the path.
        wall_color: One of the WALL_COLORS keys.
        use_color: Whether to emit ANSI escape sequences.
    Returns:
        The maze as lines of text, without a trailing newline.
    Raises:
        ValueError: If the maze, path or colour is invalid.
    """
    # 外部から直接呼ばれても、不正な入力を描画しないよう検証する。
    shortest: str = solve(data)
    # 通行可能性と出口への到達を確認し、座標タプルのリストcellsを受け取る。
    cells: list[tuple[int, int]] = trace_path(data, path)
    # 同じ最短距離の別経路も許可するため、文字列でなく長さを比較する。
    if len(path) != len(shortest):
        # 通行可能でも最短でない経路は描画しない。
        raise ValueError("The supplied path is not a shortest path.")
    # ANSIコードは定義済みの色だけを選択できるようにする。
    if wall_color not in WALL_COLORS:
        # 定義されていない色名を通知する。
        raise ValueError("Unknown wall colour.")
    # 二次元リストcanvasに壁を描き、経路と入口・出口を後から重ねる。
    canvas: list[list[str]] = build_canvas(data["grid"])
    # 壁と同じ寸法計算で、経路と入口・出口を中央へ配置する。
    step_x, step_y, centre_x, centre_y = cell_layout()
    # 経路を表示する場合、セル間も点でつなぐ。
    if show_path:
        # 最初のセルの中央から描画を始める。
        px = cells[0][0] * step_x + centre_x
        # 入口セルの中心の縦位置を求める。
        py = cells[0][1] * step_y + centre_y
        # 経路の描画開始位置に点を置く。
        canvas[py][px] = "."
        # 次のセルの中央まで、1文字ずつ点を描く。
        for x, y in cells[1:]:
            # 次に到達するセルの中心を描画座標へ変換する。
            tx, ty = x * step_x + centre_x, y * step_y + centre_y
            # 隣のセルの中心へ到達するまで、文字単位で進む。
            while (px, py) != (tx, ty):
                # 目的位置が右側にあるか調べる。
                if px < tx:
                    # 描画位置を右へ1文字進める。
                    px += 1
                # 目的位置が左側にあるか調べる。
                elif px > tx:
                    # 描画位置を左へ1文字進める。
                    px -= 1
                # 横位置が一致した後、目的位置が下側にあるか調べる。
                elif py < ty:
                    # 描画位置を下へ1行進める。
                    py += 1
                # 横位置が一致し、目的位置が上側に残る場合を扱う。
                else:
                    # 描画位置を上へ1行進める。
                    py -= 1
                # 検証済みの経路なので、壁を横切ることはない。
                canvas[py][px] = "."
    # 入口・出口は経路の点より優先する。
    for key, marker in (("entry", "S"), ("exit", "G")):
        # 入口または出口のセル座標を取り出す。
        x, y = data[key]
        # 対応するセルの中心にSまたはGを上書きする。
        canvas[y * step_y + centre_y][x * step_x + centre_x] = marker
    # linesは各行の文字列を格納するリスト。最後に改行で連結する。
    lines: list[str] = []
    # 描画用リストの各行を順番に取り出す。
    for row in canvas:
        # この行の文字列を空で用意する。
        line: str = ""
        # 行の文字を左から順に処理する。
        for character in row:
            # 壁だけに色を付け、直後にリセットして他の文字へ漏らさない。
            if use_color and character in "+-|":
                # 選択した壁色のANSI制御文字を先に追加する。
                line += "\033[" + WALL_COLORS[wall_color] + "m"
                # 壁文字を追加した直後に装飾を解除する。
                line += character + ANSI_RESET
            # 経路・目印・空白、または色なし表示の場合を扱う。
            else:
                # 制御文字を付けずに、その文字を追加する。
                line += character
        # 完成した1行を出力用のリストへ追加する。
        lines.append(line)
    # printは呼出元に任せ、テストやファイル保存にも使えるようにする。
    return "\n".join(lines)


# 課題指定の16進数形式で、迷路と最短経路をファイルへ保存する。
def write_maze(data: dict[str, Any], path: str, filename: str) -> None:
    """Write the subject's hexadecimal maze, coordinates and shortest path.

    Raises:
        ValueError: If maze or path is invalid.
        OSError: If the output file cannot be written.
    """
    # 出力前に迷路と最短経路を検証する。
    shortest: str = solve(data)
    # 渡された経路が壁を通らず出口まで到達することを確かめる。
    trace_path(data, path)
    # 最短経路と同じ歩数であるか確認する。
    if len(shortest) != len(path):
        # 最短ではない経路を出力する前に処理を中断する。
        raise ValueError("The supplied path is not a shortest path.")
    # linesは出力行の文字列を格納するリスト。全行を作ってからファイルを開く。
    lines: list[str] = []
    # 迷路の行を上から順に出力文字列へ変換する。
    for row in data["grid"]:
        # この行の16進数文字列を空で用意する。
        line: str = ""
        # 各セルの壁情報を左から順に取り出す。
        for cell in row:
            # 下位4ビットだけを出力し、31を2文字の1fにしない。
            line += format(cell & ALL_WALLS, "x")
        # 1行分の壁情報を出力用リストへ追加する。
        lines.append(line)
    # 迷路とフッターの間に空行を置く。
    lines.append("")
    # 入口、出口の順に座標行を作成する。
    for key in ("entry", "exit"):
        # 現在の座標のxとyを取り出す。
        x, y = data[key]
        # 課題のx,y形式に整えて座標を追加する。
        lines.append(f"{x},{y}")
    # ASCII表示の表示／非表示にかかわらず、経路は出力する。
    lines.append(path)
    # withで確実に閉じ、OSによらず各行末をLFに統一する。
    with open(filename, "w", encoding="utf-8", newline="\n") as stream:
        # 行をLFでつなぎ、最終行にも改行を付けて書き込む。
        stream.write("\n".join(lines) + "\n")


# 一時画面の開始と終了を管理し、対話処理を呼び出す。
def run_viewer(
    generate: Callable[[], dict[str, Any]], output_file: str,
    notices: list[str] | None = None,
) -> int:
    """Use a temporary terminal screen and restore it on every exit path."""
    # VS Codeの統合ターミナルはTTYだが、出力パネルはTTYではない。
    terminal: bool = sys.stdout.isatty() and os.getenv("TERM") != "dumb"
    # 1049hで一時画面へ切り替え、迷路の更新を通常の履歴に残さない。
    if terminal:
        # 改行せず直ちに一時画面への切替を端末へ送る。
        print(ANSI_ENTER_SCREEN, end="", flush=True)
    # 画面制御に対応しない出力先の場合を扱う。
    else:
        # 端末でない出力先には、画面の上書きを要求できないことを伝える。
        print("Screen redraw unavailable. "
              "Use the VS Code integrated terminal.")
    # finallyにより、q・Ctrl+C・入力終了・例外のいずれでも画面を復元する。
    try:
        # 対話処理の終了コードを呼出元へ返す。
        return _run_viewer(generate, output_file, notices)
    finally:
        # 一時画面を使った場合だけ復元処理を行う。
        if terminal:
            # 色を解除し、1049lで起動前の通常画面へ戻す。
            print(ANSI_RESET + ANSI_LEAVE_SCREEN, end="", flush=True)


# Callable[[], dict[str, Any]]は、引数なしで迷路辞書を返す関数の型。
# 生成器を直接importせず、関数を受け取ることで担当間の結合を抑える。
def _run_viewer(
    generate: Callable[[], dict[str, Any]], output_file: str,
    notices: list[str] | None = None,
) -> int:
    """Generate, solve, save and display mazes with an interactive menu.

    Args:
        generate: Callback returning a fresh maze with entry/exit/grid.
        output_file: Destination in the subject's hexadecimal format.
        notices: Persistent messages, for example an omitted 42 pattern.
    Returns:
        Zero on normal exit, one on initial generation/output failure.
    """
    # 端末への出力時だけ画面消去と色を使い、リダイレクト時は使わない。
    terminal: bool = sys.stdout.isatty() and os.getenv("TERM") != "dumb"
    # NO_COLORが設定されている場合は、利用者の色なし設定を尊重する。
    use_color: bool = terminal and "NO_COLOR" not in os.environ
    # 初期状態は最短経路を表示する。
    show_path: bool = True
    # colorsは色名の文字列リスト。辞書WALL_COLORSのキーを挿入順に保持する。
    colors: list[str] = list(WALL_COLORS)
    # 最初は色リストの先頭を選ぶ。
    color_index: int = 0
    # 最初の生成・検証・保存が成功してから操作メニューに入る。
    try:
        # dataは迷路の辞書。deepcopyで内部の座標リストと二次元リストも複製する。
        data: dict[str, Any] = deepcopy(generate())
        # 最初の迷路を検証して最短経路を求める。
        path: str = solve(data)
        # 表示を始める前に迷路と経路を保存する。
        write_maze(data, path, output_file)
    # 入力終了と割込みを、利用者による終了として扱う。
    except (EOFError, KeyboardInterrupt):
        # 終了したことを表示する。
        print("\nGoodbye.")
        # 正常終了を示す0を返す。
        return 0
    # 別担当の生成関数も呼ぶ境界なので、通常例外を表示して終了する。
    except Exception as error:
        # 初回の生成・検証・保存の失敗理由を標準エラーへ表示する。
        print(f"Error: {error}", file=sys.stderr)
        # 有効な迷路を用意できなかったことを終了コード1で知らせる。
        return 1
    # メッセージは描画後に表示し、画面消去で消えないようにする。
    message: str = ""
    # 終了操作があるまで、表示と入力受付を繰り返す。
    while True:
        # 各回の処理失敗を捕捉し、再操作できるようにする。
        try:
            # screenは表示文字列のリスト。最初の迷路文字列は複数行を含む。
            screen: list[str] = [render_maze(
                data, path, show_path, colors[color_index], use_color)]
            # 壁・経路・入口・出口を文字でも識別できるようにする。
            screen.append("S: entry  G: exit  .: path  #: 42")
            # 経路の歩数と現在選んでいる壁色を表示に加える。
            screen.append(f"Steps: {len(path)} | "
                          f"Wall colour: {colors[color_index]}")
            # 色を使わない環境か確認する。
            if not use_color:
                # 色の切替が見えない理由を表示に加える。
                screen.append("Colour output is disabled in this environment.")
            # 生成器から継続表示する通知があるか確認する。
            if notices:
                # 通知を元の順序で取り出す。
                for notice in notices:
                    # 各通知を画面へ追加する。
                    screen.append(notice)
            # 直前の操作について知らせるメッセージがあるか確認する。
            if message:
                # 操作結果やエラーを今回の画面に追加する。
                screen.append(message)
                # 同じ操作メッセージを次回も繰り返さないよう空にする。
                message = ""
            # メニューも同じ出力に含め、入力前に画面を完成させる。
            screen.append("[r] regenerate [p] path [c] colour [q] quit > ")
            # 画面を超える出力はスクロールするため、描く前に寸法を確認する。
            if terminal:
                # plainは色指定を除いた各表示行の文字列リスト。以下のループで作る。
                plain: list[str] = []
                # 迷路は複数行を含むため、画面全体を表示上の1行ずつに分ける。
                for line in "\n".join(screen).split("\n"):
                    # 正規表現でANSIの色指定を除き、文字幅の計算対象から外す。
                    plain_line: str = re.sub(r"\x1b\[[0-9;]*m", "", line)
                    # 装飾を除いた行を元の順序で保持する。
                    plain.append(plain_line)
                # 現在の端末の列数と行数を取得する。
                size: os.terminal_size = shutil.get_terminal_size()
                # 最も長い表示行の幅を、入力欄の幅と分けて求める。
                content_width: int = max(len(line) for line in plain)
                # 入力文字の折り返しを避けるため、メニューの後に余白を確保する。
                prompt_width: int = len(plain[-1]) + INPUT_COLUMN_RESERVE
                # 表示本文と入力欄の両方が収まる幅を選ぶ。
                needed_width: int = max(content_width, prompt_width)
                # Enterによる改行が最下行でスクロールしないよう1行空ける。
                needed_height: int = len(plain) + INPUT_ROW_RESERVE
                # 画面の幅または高さが必要寸法に足りないか調べる。
                if (size.columns < needed_width
                        or size.lines < needed_height):
                    # 迷路を途中まで流さず、必要寸法を伝えてサイズ変更を待つ。
                    print(ANSI_CLEAR, end="")
                    # 迷路全体を収めるために必要な列数と行数を伝える。
                    print(f"Need {needed_width} cols x {needed_height} rows.")
                    # 端末を広げて再試行する操作と、終了操作を案内する。
                    print("Enlarge terminal; Enter retries, q quits.")
                    # 入力前後の空白と大文字小文字の差を除いて終了指示を判定する。
                    if input().strip().lower() == "q":
                        # 小さい端末のまま終了を選んだ場合も正常終了にする。
                        return 0
                    # メインの表示ループへ戻り、変更後の端末サイズを測り直す。
                    continue
            # 2Jは現在の画面を消去し、Hはカーソルを左上へ移動する。
            # リダイレクト時は制御文字を出さず、通常のテキストにする。
            clear: str = ANSI_CLEAR if terminal else ""
            # flush=Trueで即時反映し、end=""で入力欄の後に改行しない。
            print(clear + "\n".join(screen), end="", flush=True)
            # メニューは表示済みなので、inputにはプロンプトを渡さない。
            command: str = input().strip().lower()
            # 終了コマンドか確認する。
            if command == "q":
                # 対話処理を正常終了し、一時画面の復元処理へ戻る。
                return 0
            # 経路の表示切替コマンドか確認する。
            if command == "p":
                # TrueとFalseを反転し、次回の描画へ反映する。
                show_path = not show_path
            # 壁色の切替コマンドか確認する。
            elif command == "c":
                # 最後の色の次は、剰余演算で先頭の色へ戻す。
                color_index = (color_index + 1) % len(colors)
            # 迷路の再生成コマンドか確認する。
            elif command == "r":
                # new_dataは新しい迷路の辞書。内部リストも複製し、検証・保存後に切り替える。
                new_data: dict[str, Any] = deepcopy(generate())
                # 新しい迷路を検証し、その最短経路を求める。
                new_path: str = solve(new_data)
                # 新しい迷路の保存が成功するまで現在の表示データを維持する。
                write_maze(new_data, new_path, output_file)
                # 生成・検証・保存に成功した迷路と経路へ同時に切り替える。
                data, path = new_data, new_path
            # 定義されていないコマンドが入力された場合を扱う。
            else:
                # 次の画面で使用可能なコマンドを知らせる。
                message = "Please enter r, p, c or q."
        # Ctrl+Cや入力終了を通常の終了操作として扱う。
        except (EOFError, KeyboardInterrupt):
            # 利用者の終了操作を受け付けたことを表示する。
            print("\nGoodbye.")
            # 入力終了や割込みも正常終了とする。
            return 0
        # 再生成などの失敗を通知し、最後に成功した迷路の操作を続ける。
        except Exception as error:
            # 失敗理由を次回の画面で表示するため保存する。
            message = f"Error: {error}"


# ファイルの行形式だけを解析し、型変換前の文字列辞書を返す。
def parse_format_file(filename: str) -> dict[str, str]:
    """Parse KEY=VALUE lines, rejecting duplicates and empty values.

    Raises:
        OSError: If the UTF-8 file cannot be read.
        ValueError: If line syntax, duplicate keys or empty values are found.
    """
    # valuesは型変換前だけ使う辞書。キー名と値を文字列で保持する。
    values: dict[str, str] = {}
    # UTF-8 BOMも許容し、正常時・例外時ともwithでファイルを閉じる。
    with open(filename, encoding="utf-8-sig") as stream:
        # エラー位置を示せるよう、1始まりの行番号を付ける。
        for number, raw in enumerate(stream, start=1):
            # 行の前後の空白と改行を除く。
            line: str = raw.strip()
            # 空行とコメント行かを確認する。
            if not line or line.startswith("#"):
                # 設定ではない行を飛ばす。
                continue
            # キーと値を分ける記号の欠落を調べる。
            if "=" not in line:
                # 形式が不正な行番号を通知する。
                raise ValueError(f"Line {number}: expected KEY=VALUE.")
            # 出力パスに含まれる=を壊さないよう最初の1つだけで区切る。
            key, value = line.split("=", 1)
            # キー名を大文字にそろえ、前後の空白を除く。
            key, value = key.strip().upper(), value.strip()
            # 大文字小文字だけ違う重複キーも検出する。
            if key in values:
                # 黙って上書きせず、重複を通知する。
                raise ValueError(f"Line {number}: duplicate key {key}.")
            # 値が空でないか確認する。
            if not value:
                # 空の値がある行とキーを通知する。
                raise ValueError(f"Line {number}: empty value for {key}.")
            # 正規化済みのキーと文字列値を記録する。
            values[key] = value
    # キーの許可・必須判定と型変換はConfigへ任せる。
    return values


# mainへは辞書を渡さず、値の検証と型変換が済んだConfigを返す。
def read_config(filename: str) -> Config:
    """Read a config file and return validated, typed configuration values."""
    # 書式解析の結果をConfigのクラスメソッドへ渡す。
    return Config.check_value_file(parse_format_file(filename))


# 設定の座標文字列を、整数2つのタプルへ変換する。
def parse_coordinate(value: str, name: str) -> tuple[int, int]:
    """Parse one x,y coordinate, raising ValueError on malformed input."""
    # partsはカンマで分割した文字列のリスト。後で要素数と整数への変換を検証する。
    parts: list[str] = value.split(",")
    # カンマで区切った要素数がxとyの2つか確認する。
    if len(parts) != COORDINATE_DIMENSIONS:
        # 座標の要素数が違う設定項目を通知する。
        raise ValueError(f"{name} must use x,y format.")
    # 整数変換の失敗に設定項目名を付けられるようにする。
    try:
        # xとyを整数へ変換し、座標タプルを返す。
        return int(parts[0]), int(parts[1])
    # どちらかの値を整数に変換できなかった場合を扱う。
    except ValueError as error:
        # 元の例外を保持しつつ、座標の形式エラーを通知する。
        raise ValueError(f"{name} must contain two integers.") from error


# 型変換済みのConfigから生成器を作る。ここでは文字列の再変換は不要。
def create_generator(config: Config) -> MazeGenerator:
    """Construct a generator from typed settings and validate its layout."""
    # 図形の配置やループの確保が可能かは、従来どおり生成器が検証する。
    return MazeGenerator(
        width=config.width, height=config.height, entry=config.entry,
        exit=config.exit_pos, perfect=config.perfect, seed=config.seed,
    )


# 引数の受付から対話表示までをつなぎ、終了コードを返す。
def main() -> int:
    """Run with one config argument; return 0 on success or 1 on error."""
    # 設定ファイル以外の引数を受け付けない。
    if len(sys.argv) != 2:
        # 正しい起動方法を標準エラー出力へ表示する。
        print("Usage: python3 a_maze_ing.py config.txt", file=sys.stderr)
        # 引数の誤りを終了コード1で知らせる。
        return 1
    # 設定・生成・表示で発生する例外をアプリの入口で受け止める。
    try:
        # コマンドラインで指定された設定ファイルを読み込む。
        config: Config = read_config(sys.argv[1])
        # Configの型変換済み属性を渡し、再生成にも使う生成器を用意する。
        generator: MazeGenerator = create_generator(config)
        # 出力先の解釈はカレントディレクトリ基準。設定ファイルは守る。
        source: str = os.path.realpath(sys.argv[1])
        # 出力先も実体の絶対パスへそろえ、設定ファイルと比較する。
        destination: str = os.path.realpath(config.output_file)
        # 設定ファイルと出力先が同じパスを指していないか確認する。
        if source == destination:
            # 設定ファイル自身への書き込みを禁止する。
            raise ValueError("OUTPUT_FILE must not overwrite the config.")
        # 既存の出力先が、別名でも同じ実体を指すか確認する。
        if (os.path.exists(destination)
                and os.path.samefile(source, destination)):
            # ハードリンクなどによる設定ファイルの上書きも禁止する。
            raise ValueError("OUTPUT_FILE must not overwrite the config.")
        # generateはメソッドも関数として渡せる。r操作のたびに呼ばれる。
        return run_viewer(generator.generate, config.output_file,
                          generator.notices)
    # 初期化中のCtrl+Cも利用者による終了として扱う。
    except KeyboardInterrupt:
        # 終了操作を受け付けたことを表示する。
        print("\nGoodbye.")
        # 割込みによる終了を正常終了とする。
        return 0
    # 設定やファイル操作などの通常例外をまとめて扱う。
    except Exception as error:
        # アプリ境界で通常例外を表示し、予期しないトレースバックを防ぐ。
        print(f"Error: {error}", file=sys.stderr)
        # 処理に失敗したことを終了コード1で知らせる。
        return 1


# import時には起動せず、直接実行時だけmainを呼ぶ。
if __name__ == "__main__":
    # mainの戻り値をプロセスの終了コードとして渡す。
    sys.exit(main())
