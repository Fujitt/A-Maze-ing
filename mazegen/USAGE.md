# mazegen

Python 3.10+、実行時の外部依存なし。迷路生成と解法を公開するパッケージです。
迷路は値を1つずつ渡して作るほか、設定ファイルのパスから作ることもできます。
設定ファイルの読み込み以外のファイル入出力と、端末操作は含みません。

```python
from mazegen import Maze, MazeError

try:
    maze = Maze(
        20, 15,
        entry=(0, 0), exit_=(19, 14),
        perfect=False, seed=42,
    )
    path = maze.solve()
except MazeError as e:
    raise SystemExit(f"Error: {e}")

grid = maze.grid  # 盤面のコピー。grid[y][x]で参照

if not maze.has_ft_pattern:
    print('迷路が小さいため "42" を省略しました。')

# 同じインスタンスで再生成すると、乱数列を先へ進める。
maze.generate()
next_grid = maze.grid
next_path = maze.solve()
```

設定ファイルから作る場合は `Maze.from_config` を使います。

```python
from mazegen import ConfigError, Maze, MazeError

try:
    maze = Maze.from_config("config.txt")
except ConfigError as e:  # MazeErrorのサブクラスなので先に捕まえる
    raise SystemExit(f"ConfigError: {e}")
except MazeError as e:
    raise SystemExit(f"MazeError: {e}")

maze.output_file  # 設定ファイルのOUTPUT_FILE。書き出しは呼出元で行う
```

## API

- `Maze(width, height, *, entry, exit_, perfect, seed=None)`：
  迷路クラス。寸法は正の整数、座標は整数2要素のタプル(x, y)。
  `entry`・`exit_`・`perfect`・`seed` はキーワードで渡し、`perfect` は省略できません。
  入口と出口は迷路内の異なるセルとし、42のセルには置けません。
  インスタンスを作った時点で最初の迷路を生成します。
- `Maze.from_config(path) -> Maze`：設定ファイルを読み、その値を1つずつ `Maze(...)` に渡して作ります。
  値の確認は `Maze(...)` と同じです。形式は「設定ファイル」を参照してください。
- `generate() -> None`：新しい迷路を生成し、インスタンスが持つ迷路を置き換えます。
- `solve() -> str`：今の迷路の最短経路をN/E/S/Wの文字列で返します。
  BFSで探索し、同距離の場合はN/E/S/W順で選びます。
- `grid: list[list[int]]`：迷路のコピーを返す、読み取り専用プロパティ。
- `width`・`height`・`entry`・`exit`・`perfect`：作成時に渡した値を返す、読み取り専用プロパティ。
  引数名は組み込みの `exit` と区別するため `exit_` ですが、プロパティ名は `exit` です。
- `has_ft_pattern: bool`：迷路が小さく42を置けなかったときに `False` を返す、読み取り専用プロパティ。
  `Maze` は標準出力を直接操作しないので、必要なら呼出元で表示してください。
- `output_file: str | None`：`from_config` で作ったときの `OUTPUT_FILE` を返す、読み取り専用プロパティ。
  値を直接渡して作ったときは `None` です。`Maze` はパスを持つだけで、ファイルには書き出しません。
- `MazeError`：このパッケージが呼出元へ投げる例外。
- `ConfigError`：設定ファイルを読めない・形式が正しくないときに `from_config` が投げる例外。
  `MazeError` のサブクラスなので、`MazeError` だけ捕まえても受け取れます。

## 設定ファイル

1行に1つ `KEY=VALUE` で書きます。空行と `#` で始まる行は読み飛ばします。
キーは大文字小文字を区別せず、キーと値の前後の空白は無視します。

| キー | 必須 | 値 |
| --- | --- | --- |
| `WIDTH`・`HEIGHT` | 必須 | 整数 |
| `ENTRY`・`EXIT` | 必須 | `x,y`（例：`0,1`） |
| `OUTPUT_FILE` | 必須 | 出力ファイルのパス（`maze.output_file` で読める） |
| `PERFECT` | 省略可 | `True` または `False`（大文字小文字を区別しない）。省略すると `False` |
| `SEED` | 省略可 | 整数。省略すると `None` |

知らないキー、足りないキー、同じキーの重複、値の型が合わないものは `ConfigError` です。
迷路として成り立たない値（範囲外の入口など）は、値を直接渡したときと同じく `MazeError` です。

## 公開範囲

課題のChapter VIに従い、利用者は `Maze` をimportしてインスタンス化します。
公開する名前は `Maze`・`MazeError`・`ConfigError` の3つだけです。

| 公開する操作・属性 | 型・役割 |
| --- | --- |
| `Maze(...)` | 寸法・入口・出口・モード・seedを渡して初期化し、最初の迷路を生成 |
| `Maze.from_config(path)` | 設定ファイルの値で初期化し、最初の迷路を生成 |
| `maze.generate()` | 新しい迷路を生成し、持っている迷路を置き換える。戻り値はない |
| `maze.solve()` | 今の迷路の最短経路をN/E/S/Wの文字列で返す |
| `maze.grid` | 迷路のコピーを返す、代入不可のプロパティ |
| `maze.width` など | 作成時に渡した値を返す、代入不可のプロパティ |
| `maze.has_ft_pattern` | 42を置けたかを返す、代入不可のプロパティ |
| `maze.output_file` | 設定ファイルの `OUTPUT_FILE` を返す、代入不可のプロパティ |
| `MazeError` | 引数・生成・解法の失敗を通知する例外 |
| `ConfigError` | 設定ファイルの失敗を通知する、`MazeError` のサブクラス |

迷路を作る `MazeGenerator`、経路を求める `solve` 関数、設定ファイルを読む `validate_config` は
`Maze` の中だけで使い、公開しません。
`grid` はコピーを返すので、利用側が `Maze` の持つ迷路を書き換えることはできません。
経路は常に `maze.solve()` で求めてください。

設定・盤面・乱数器などは `_width`・`_grid`・`_rng` のような内部属性です。
`_carve()`・`_braid()` などの内部メソッドも、利用側から直接呼び出さないでください。
`_` は内部用という慣習であり、アクセス禁止機能ではありません。
内部APIの直接利用による動作や互換性は保証しません。「呼ぶとPythonの未定義動作になる」
という意味ではありません。`__all__` は `import *` の対象の指定です。

`grid` は盤面の各行を独立して返します。返されたセルを書き換えても、
`Maze` の内部状態は変化しません。最短経路は変更できない `str` で返します。
生成に失敗した場合は例外を呼出元へ通知し、直前の迷路を維持します。
失敗した試行でも乱数列は進む場合があります。

`MazeGenerator` と `solve` は公開しなくなりました。次のように置き換えてください。

| 以前 | 今 |
| --- | --- |
| `MazeGenerator(..., exit=...)` | `Maze(..., exit_=...)` |
| `generator.generate()` の戻り値 | `maze.generate()` のあとの `maze.grid` |
| `generator.get_maze()` | `maze.grid` |
| `generator.get_solution()`・`solve(data)` | `maze.solve()` |
| `generator.notices` | `maze.has_ft_pattern` |
| `ValueError` | `MazeError` |

配布名は課題用の `1.0.0` を維持し、ソースと配布ファイルを同時更新します。
既存のインストール先は `pip install --force-reinstall ./mazegen-1.0.0-py3-none-any.whl`
で更新してください。

## データ形式

`grid` は整数の二次元リストで、grid[y][x]の順で参照します。
`entry`・`exit` は、渡すときも読み出すときもタプル(x, y)です。
通常の壁情報は0〜15、42セルは31です。
下位4ビットが北1・東2・南4・西8の壁を表し、立っているビットが閉鎖を表します。
生成開始時の15は未処理セルで、完成時には残りません。31だけが全閉鎖で残ります。
この内部形式は課題の1桁16進数の出力形式とは異なります。
出力時は`cell & 15`で31を15（f）に変換してください。

## モードと制約

完全迷路はランダム化DFSの全域木です。座標タプルを格納するリスト変数stackを、
後入れ先出しのスタックとして使います。訪問済み座標は集合seenに保持します。通常モードはそこから行き止まりの壁を
開け、独立ループを2個以上、通常の行き止まりを2個以下にします。
通常モードの四隅と中央は到達可能な通路です。偶数寸法の中央は最大4候補の
うち1つ以上を通路とします（提供された解析スクリプトと同じ解釈）。
3x3の壁なし領域を作る壁の除去は取り消します。
42と外周に囲まれ追加開通不能な行き止まりは、解析スクリプト同様に
「通常の行き止まり」から除外します。ボーナスの行き止まりゼロは保証しません。

42は7x5文字に周囲1セルの通路を加えるため、9x7未満の寸法では省略し、`has_ft_pattern` が `False` になります。
配置候補は中央に近い順に調べ、入口・出口・中央を塞がず通路を分断しない場所を
選びます。大きさは足りても、入口出口の指定と両立できない場合はMazeErrorです。
1列の通常モードや2x2など、2ループを作れない配置はMazeErrorです。
通常モードは迷路を作り直しません。壁を開けたあとでループや行き止まりの
条件を満たさなければ、seedの変更を促すMazeErrorを返し、不適合の迷路は返しません。

## 再現性

同じPython環境で同じ引数とseedから新規インスタンスを作ると、最初の迷路と
その後の生成列が再現します。generate()はseedをリセットしません。
再生成は新しい乱数による試行であり、組合せの少ない迷路では同じ形になることも
あります。Pythonのバージョンをまたぐ完全一致は保証しません。

## エラー

設定・生成・解法の不適合はMazeErrorで通知します。ライブラリの呼出元で
捕捉してください。設定ファイルの失敗はそのサブクラスのConfigErrorです。
分けて扱う場合は、ConfigErrorをMazeErrorより先に捕まえてください。
`grid` のコピーを変更しても、`Maze` 内部の迷路には影響しません。

## ビルド・再利用

ルートで`python -m build --outdir .`を実行すると、コードとこの説明書を含む
`mazegen-1.0.0-py3-none-any.whl`と`mazegen-1.0.0.tar.gz`が作られます。
別の仮想環境で`pip install /path/to/mazegen-1.0.0-py3-none-any.whl`として
インストールできます。MIT Licenseで再利用・配布が可能です。

## 型情報の配布（py.typed）

このパッケージにはPEP 561の目印である空の `py.typed` を同梱しています。
型情報そのものは各Pythonファイルの型注釈に記述されています。
別環境へインストールした利用側でも、mypyなどで引数・戻り値の型を検査するために使います。
実行時の検証を追加するファイルではありません。空のまま配布物へ含めてください。
詳しい使用例とビルド設定はリポジトリのREADMEの「py.typedの役割」に記載しています。
仕様：[PEP 561](https://peps.python.org/pep-0561/)。
