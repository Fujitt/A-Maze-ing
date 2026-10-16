*This project has been created as part of the 42 curriculum by ynishiuc, yufujita.*

# A-Maze-ing

## English

### Description
A reusable Python maze generator with two modes: perfect (a connected,
acyclic maze) and imperfect (a multi-route board suitable for a Pac-Man-like
game). The application solves shortest paths with breadth-first search (BFS),
renders the maze in a terminal, and saves a hexadecimal wall map and route.

### Installation and usage
Python 3.10 or later is required. Run these commands from the project root:

```sh
python3 -m venv .venv
source .venv/bin/activate
make install
make run
# Alternatively:
python3 a_maze_ing.py config.txt
```

The interactive terminal commands are:

| Key + Enter | Action |
|---|---|
| `r` | Generate a new maze and update the output file |
| `p` | Show or hide the shortest path |
| `c` | Cycle wall colours |
| `q` | Quit |
| Ctrl+C / Ctrl+D | Exit gracefully and restore the terminal |

The viewer restores the previous terminal screen on exit and resets ANSI
colours. On terminals that are too small, resize and press Enter to retry.
When input or output is redirected, it prints and saves the initial maze
without waiting for an interactive command. Set `NO_COLOR=1` to disable
ANSI colour output. The initial maze is saved before the viewer starts.

### Configuration
`config.txt` contains one `KEY=VALUE` pair per line. Empty lines and lines
starting with `#` are ignored.

| Key | Description | Example |
|---|---|---|
| WIDTH | Number of columns (positive integer) | `WIDTH=10` |
| HEIGHT | Number of rows (positive integer) | `HEIGHT=12` |
| ENTRY | Entry coordinates `(x,y)` | `ENTRY=0,1` |
| EXIT | Distinct exit coordinates `(x,y)` | `EXIT=6,1` |
| OUTPUT_FILE | Maze output path | `OUTPUT_FILE=maze.txt` |
| PERFECT | `True` for perfect; `False` for multi-route | `PERFECT=False` |
| SEED | Optional integer seed for reproducibility | `SEED=42` |

The output consists of `HEIGHT` rows of `WIDTH` hexadecimal wall digits,
a blank line, entry and exit coordinates on separate lines, and the shortest
route expressed as N/E/S/W. Every line ends with LF. Closed walls have bits
N=1, E=2, S=4 and W=8. The internal value 31 marks a cell in the "42"
pattern; it is written as `f` using the lower four bits.

### Algorithms
`mazegen/perfect_mazegen.py` constructs a randomized connected spanning
tree for perfect mazes, giving a unique path between any two reachable cells.
For imperfect mazes, `mazegen/imperfect_mazegen.py` adds selected passages
while checking connectivity, loops, dead ends and fully open 3x3 regions.
Additional loops provide alternate routes for Pac-Man-like gameplay.
`mazegen/solver.py` uses BFS to compute a shortest path when all moves have
equal cost. See `mazegen/USAGE.md` for the reusable API.

### Reusable Python package
Import the public `mazegen.Maze` class, configure the maze and access the
returned grid or solution:

```python
from mazegen import Maze

maze = Maze(10, 12, entry=(0, 1), exit_=(6, 1), perfect=False, seed=42)
print(maze.grid)
print(maze.solve())
maze.generate()
```

`Maze.from_config(path)` also loads the configured output filename. The
`mazegen-*.whl` and `mazegen-*.tar.gz` artifacts can be installed in other
Python environments. Source and build configuration are included in
`mazegen/`, `pyproject.toml` and `LICENSE.md`.

### Build, tests and maintenance

```sh
make test
make lint
make build
make clean
```

Some size/seed combinations may be rejected if a valid maze cannot be
constructed. Colour changes affect walls only; the shortest-path toggle
changes the display, not the saved path.

### Team and development
- `yufujita`: maze-generation implementation and integration of the two
  generation modes.
- `ynishiuc`: shortest-path/terminal visualization integration, command
  interface, packaging and documentation support.

Development combines the reusable generation component with the terminal
application. Keeping generation, solving, display and packaging separated
makes later changes easier to verify through tests and code review.

> **⚠️ DEVELOPER ACTION REQUIRED ⚠️**
>
> Confirm the allocation of responsibilities above against the actual Git
> history and update it if necessary. Add the team's real development
> timeline, challenges and lessons learned before publishing the final
> project documentation. These details cannot be verified from source code.

### Resources and AI use
- Project subject: `en.subject.pdf` (A-Maze-ing, version 2.2).
- Python `collections.deque`: https://docs.python.org/3/library/collections.html#collections.deque
- Python packaging guide: https://packaging.python.org/en/latest/tutorials/packaging-projects/

AI assistance was used for source inspection, application integration,
terminal rendering, documentation and test preparation. The developers are
responsible for reviewing and understanding the code they adopt.

### License
MIT License; see `LICENSE.md`.

---

## 日本語

### 概要
完全迷路（すべての通路が連結され、ループのない迷路）と、不完全迷路
（パックマン型ゲーム向けの複数経路を持つ迷路）に対応した、再利用可能な
Python製迷路生成プログラムです。BFS（幅優先探索）による最短経路の算出、
ターミナルでの描画、16進数の壁情報と経路のファイル保存ができます。

### インストールと起動
Python 3.10以降を使用してください。プロジェクトのルートで実行します。

```sh
python3 -m venv .venv
source .venv/bin/activate
make install
make run
# または以下を実行します。
python3 a_maze_ing.py config.txt
```

対話式ターミナルでの操作方法：

| キー + Enter | 操作 |
|---|---|
| `r` | 迷路を再生成し、出力ファイルを更新 |
| `p` | 最短経路の表示／非表示を切り替える |
| `c` | 壁色を順に切り替える |
| `q` | 終了 |
| Ctrl+C / Ctrl+D | 正常終了し、端末表示を復元 |

終了時にはターミナルの代替画面から元の画面へ戻し、ANSI文字色を
リセットします。画面が狭い場合は、端末を広げてEnterを押してください。
標準入力・標準出力がリダイレクトされている場合は、初回の迷路を
表示・保存して、対話入力を待たずに終了します。`NO_COLOR=1` を
設定するとANSI色表示を無効にできます。初回の迷路は画面表示前に保存します。

### 設定ファイル
`config.txt` は1行につき1つの `KEY=VALUE` を記述します。
空行と、`#` で始まるコメント行は無視されます。

| キー | 説明 | 記述例 |
|---|---|---|
| WIDTH | 迷路の横幅（正の整数） | `WIDTH=10` |
| HEIGHT | 迷路の縦幅（正の整数） | `HEIGHT=12` |
| ENTRY | 入口座標 `(x,y)` | `ENTRY=0,1` |
| EXIT | 入口とは異なる出口座標 `(x,y)` | `EXIT=6,1` |
| OUTPUT_FILE | 出力ファイルのパス | `OUTPUT_FILE=maze.txt` |
| PERFECT | `True` は完全迷路、`False` は複数経路 | `PERFECT=False` |
| SEED | 再現性を得るための省略可能な整数 | `SEED=42` |

出力ファイルには、`WIDTH` 桁の16進数の壁情報を `HEIGHT` 行、空行、
入口座標と出口座標をそれぞれ1行、最短経路をN/E/S/Wで記載します。
各行末はLFです。閉じた壁のビットは北N=1、東E=2、南S=4、西W=8です。
「42」パターンのセルを表す内部値31は、下位4ビットを使用して `f` と
書き出します。

### アルゴリズム
`mazegen/perfect_mazegen.py` はランダム化した連結な全域木を作り、
完全迷路の通路を生成します。木構造では、連結した2セル間の経路が
一意に定まります。不完全迷路では、`mazegen/imperfect_mazegen.py` が
接続性、ループ、行き止まり、壁のない3×3領域を確認しながら通路を
追加します。ループを持たせることで、パックマン型ゲームに代替経路を
用意できます。`mazegen/solver.py` は各移動コストが等しい迷路に対し、
BFSで最短経路を求めます。公開APIの詳細は `mazegen/USAGE.md` を
参照してください。

### 再利用可能なPythonパッケージ
公開クラス `mazegen.Maze` をインポートし、設定を与えて迷路と解法を
利用します。

```python
from mazegen import Maze

maze = Maze(10, 12, entry=(0, 1), exit_=(6, 1), perfect=False, seed=42)
print(maze.grid)
print(maze.solve())
maze.generate()
```

`Maze.from_config(path)` では出力先ファイルも設定できます。
`mazegen-*.whl` と `mazegen-*.tar.gz` は別環境へインストール可能な配布物です。
`mazegen/`、`pyproject.toml`、`LICENSE.md` から再ビルドできます。

### ビルド・テスト・保守

```sh
make test
make lint
make build
make clean
```

寸法やシードによっては、有効な迷路を生成できずに処理を拒否する場合が
あります。壁色変更は壁の描画にのみ影響します。経路表示の切替は
保存済みの最短経路には影響しません。

### 開発体制
- `yufujita`：完全迷路・不完全迷路の生成アルゴリズムの実装と統合。
- `ynishiuc`：最短経路・ターミナル表示の統合、操作画面、配布設定、
  ドキュメント整備の支援。

生成・解法・描画・配布処理を分離することで、各機能の変更をテストや
レビューで追跡しやすい構造にしています。

> **⚠️ 開発者の確認・追記が必要 ⚠️**
>
> 上記の担当範囲を実際のGit履歴と照合し、異なる場合は修正してください。
> 開発の実際のスケジュール、発生した課題、振り返りはソースコードだけでは
> 確認できません。公開前に当事者が内容を追記してください。

### 参考資料とAI利用
- 課題資料：`en.subject.pdf`（A-Maze-ing、バージョン2.2）。
- Python公式 `collections.deque`：https://docs.python.org/3/library/collections.html#collections.deque
- Pythonパッケージ化：https://packaging.python.org/en/latest/tutorials/packaging-projects/

AIはソースの確認、既存機能の統合、ターミナル描画、ドキュメント作成、
テスト準備などの支援に利用しました。採用コードは開発者が内容を
確認し、理解したうえで使用します。

### ライセンス
MITライセンス。詳しくは `LICENSE.md` を参照してください。
