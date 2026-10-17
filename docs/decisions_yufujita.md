# A-Maze-ing 意思決定ログ

> 設計で決めたことと、その理由を残す。まだ決まっていないことは「未決事項」に置いておき、決まったら該当する章に D 番号を振って移す。
> 番号は design.md の D1〜D5 の続き。方針が変わったときは、元の項目を「廃止（→ Dn）」にして新しい項目を足すと経緯が残る。

## config

### D6. config は dataclass にまとめ、迷路生成クラスにはメンバを1つずつ引数で渡す

**状態**：決定（2026-10-04）

**決定**

- config ファイルの値は、構造体（dataclass の `Config`）にまとめる。
- 迷路生成クラス（`MazeGenerator`）には、`Config` のメンバを1つずつ引数で渡す。

**理由**

- 再利用するときに、パッケージの中身を見て分かりやすい。
- インスタンス化するときも分かりやすい。

**影響**

- `Config` は `a_maze_ing.py` で定義し、`mazegen` は `Config` を知らない。`main` が `Config` のメンバを1つずつ `Maze(...)` に渡す（D17）。

**変更**

- 2026-10-15：config のパースを `mazegen` に移したのに合わせて（D14）、影響の「`Config` はパッケージの外で定義し、`mazegen` は `Config` を知らない」を書き換えた。決定は変えていない。
- 2026-10-17：config のパースをパッケージの外に戻したのに合わせて（D17）、影響を書き換えた。決定は変えていない。

**関連**：D4、D7、D14、D17

### D7. config の確認は `validate_config` の中で3段階に分け、`ConfigError` は大元の呼び出し元でだけ捕まえる

**状態**：決定（2026-10-04）

**決定**

- `validate_config` の中で、次の3つを順に呼ぶ。
  - `try_open_config`：ファイルが読めるかを確認する
  - `parse_format_file`：ファイルの中身が要件に沿った形式かを確認する
  - `check_value_file`：value の型と、`OUTPUT_FILE` の出力先を確認する（D16）
- どの段階も、問題があれば `ConfigError` を投げる。
- `validate_config` では `ConfigError` を捕まえず、大元の呼び出し元（`a_maze_ing.py` の `main`）でキャッチする。

**各段階で見ること**

| 段階 | 見ること | ここでエラーにする例 |
| --- | --- | --- |
| `try_open_config` | ファイル自体を開いて扱えるか | 開けない、中身がバイナリで扱えない |
| `parse_format_file` | ファイルの中身の形式。1行ずつ確認し、形式が OK なら key と value の組を並びに追加していく | 要件の形式に沿っていない行がある（コメント行はスキップし、エラーにしない）、必須キーがそろっていない |
| `check_value_file` | `parse_format_file` が返した組の value の型。`OUTPUT_FILE` の拡張子と、config ファイル自身を指していないか（D16） | 数字がほしいのに文字が来た、`OUTPUT_FILE` が config ファイルと同じ |
| 迷路生成クラス（D8） | 迷路として成り立つ値か | `EXIT` が負の値、`ENTRY` と `EXIT` が同じ |

**理由**

- 責務を切り分けることでエラーの発生場所を特定しやすい。

**影響**

- 各段階の中で起きた `ConfigError` 以外の例外（`int()` の `ValueError` など）は、`ConfigError` に変換してから外に出す。そうしないと `main` で捕まえきれない。

**変更**

- 2026-10-17：`OUTPUT_FILE` の確認を `check_value_file` に足したのに合わせて（D16）、`check_value_file` の説明と表の行を書き換えた。3段階に分ける決定は変えていない。

**関連**：D6、D8、D16

### D8. config 側で確認するのは value の型まで。迷路として不当な値は迷路生成クラスで確認する

**状態**：決定（2026-10-04）

**決定**

- `check_value_file` では、主に value の型を確認する（数字がほしいのに文字が来た、など）。
- 迷路を生成するうえで不当な値（`EXIT` が負の値、`ENTRY` と `EXIT` が同じ、など）は、迷路生成クラスで確認する。

**理由**

- 迷路生成クラスを再配布したときに、不当な値が入ってくる可能性がある。そのため、その責務は迷路側に任せる。

**影響**

- 迷路生成クラスは不当な値に `ValueError` を投げ、`main` は `ConfigError` とは別にそれも捕まえる（D4）。

**関連**：D4（この線引きを config の関数に当てはめたもの）、D7

### D11. 型の確認は config 側と迷路生成クラスで別々に書き、関数を共通にしない

**状態**：決定（2026-10-12）、更新（2026-10-14）

**決定**

- config 側の `_parse_int`・`_parse_coord`・`_parse_bool` と、迷路側の `_check_int`・`_check_coord` は、それぞれのファイルに置いたままにする。
- config 側から `mazegen` の型チェック関数は呼ばない。

**理由**

- 名前は似ているが、やっていることが違う。config 側は文字列を型に変換し、迷路側はすでに Python の値になった引数の型を検査する。
- config 側で変換できた値は型が決まっているので、そのあとに迷路側の検査を呼んでも必ず通る。
- config の値も `Maze` に渡した時点で `check_arg_types` を通るので、迷路側の型チェックはすでに効いている。
- 迷路側の関数は `_` 始まりの非公開関数で、config 側から使うには公開範囲を広げることになる（D9 に反する）。
- 迷路側は `TypeError` を投げるので、config 側で使うと `ConfigError` に包み直す処理がいる（D7）。

**影響**

- int や座標の確認が両方のファイルに出てくるが、重複ではない。

**変更**

- 2026-10-14：`Maze` クラスを入れたのに合わせて、理由の3つ目を `MazeGenerator`・`validate_maze_args` から `Maze`・`check_arg_types` に書き換えた。決定は変えていない。

**関連**：D7、D8、D9

### D14. config のパースを `mazegen` に入れ、`Maze.from_config(path)` でも迷路を作れるようにする

**状態**：廃止（→ D17）

**決定**

- `Maze` は、これまでどおり値を1つずつ渡して作るほかに、`Maze.from_config(path)` で config ファイルのパスから作ることもできる。どちらを使うかは呼び出し元が選ぶ。
- `config_parse.py` を `mazegen/config_parse.py` に移す。`from_config` は中で `validate_config` を呼び、`Config` のメンバを1つずつ `Maze.__init__` に渡す。
- 作り方の切り替えは `__init__` の引数ではなく、別のクラスメソッドにする。
- `ConfigError` は `MazeError` のサブクラスにして公開する。2つの例外は新しい `mazegen/errors.py` に置く。
- `OUTPUT_FILE` は `Maze` では使わないが、呼び出し元がファイルに書き出せるように `maze.output_file` で読めるようにする。値を直接渡して作ったときは `None`。

**理由**

- `config_parse.py` がパッケージの外のままだと、`mazegen/maze.py` から import できるのはリポジトリ直下で動かしたときだけ。wheel を別の環境に入れると `config_parse` が入らず、`import mazegen` が `ModuleNotFoundError` になる。
- `__init__` の引数で「パスか値か」を分けると、`width` などの型注釈が `int | str` のようになり、パスと `width` を両方渡すような組み合わせを弾く処理もいる。クラスメソッドなら `__init__` はそのままで、どちらの作り方でも同じ `__init__` の確認を通る。
- `ConfigError` を `MazeError` のサブクラスにすると、パッケージの呼び出し元は `MazeError` だけ捕まえれば済む。config のエラーを分けたいときは、先に `ConfigError` を捕まえればよい。
- `MazeError` を `maze.py` に置いたまま `config_parse.py` から import すると、`maze.py` と `config_parse.py` が互いを import し合う循環 import になる。そのため例外だけ別ファイルにする。
- `OUTPUT_FILE` は迷路を作るのに使わないので、`__init__` の引数にはしない。引数にすると迷路を作る値の中に関係のない値が混ざり、値を直接渡して作るときは `None` 以外を渡す理由もない。`from_config` が `__init__` で作ったあとに `_output_file` に入れる。

**影響**

- design.md の「構成の概要」・D1・D4 は「設定ファイルのパースはパッケージの外」のままなので、別ブランチ・PR で書き換える（共有ファイルなので ynishiuc のレビューが要る）。
- `config_parse.py` は標準ライブラリだけで書いているので、パッケージに入れても実行時依存は増えない。D1 の「パッケージ内では Pydantic を使わない」は守れている。config のパースに Pydantic を使うなら、パッケージの外に戻すことになる。
- `a_maze_ing.py` の `main` は `Maze.from_config` を使う。`ConfigError` は `MazeError` のサブクラスなので、`except` は `ConfigError` を先に書く。
- 公開名は `Maze`・`MazeError`・`ConfigError` の3つになる（`__init__.py`）。

**変更**

- 2026-10-17：`OUTPUT_FILE` を `__init__` の引数にしない理由を足した。決定は変えていない。

**関連**：D1、D4、D6、D7、D9、D17

### D16. `OUTPUT_FILE` が `.txt` か、config ファイル自身でないかは `check_value_file` で確かめる

**状態**：決定（2026-10-17）

**決定**

- `check_value_file` は config ファイルのパスも引数で受け取り（`check_value_file(raw, config_path)`）、`OUTPUT_FILE` について次の2つを確かめる。満たさなければ `ConfigError` を投げる。
  - 拡張子が `.txt` であること（`os.path.splitext` で見る）。
  - `OUTPUT_FILE` がすでにあるとき、config ファイルと同じファイルでないこと（`os.path.samefile` で比べる）。
- `validate_config` は、受け取った `path` をそのまま `check_value_file` に渡す。
- 確かめるのは必須キーの確認のあと。ここまで来れば `raw["OUTPUT_FILE"]` は必ずある。

**理由**

- 出力先が config ファイルだと、迷路を書き出したときに config が消える。
- `.txt` に限ると、`a_maze_ing.py` のようなソースファイルを指定して上書きしてしまうのも防げる。
- パスの文字列を比べるだけでは、`./config.txt`、シンボリックリンク、ハードリンクのように、別名で同じファイルを指すものを見逃す。`samefile` は実体（デバイスと inode）で比べるので、これらもまとめて弾ける。`realpath` を比べる確認は別に要らない。
- config ファイルは読めた時点で存在するので、`OUTPUT_FILE` がまだないなら config と同じファイルではありえない。そのときは `samefile` を呼ばない（呼ぶと `FileNotFoundError` になる）。
- `OUTPUT_FILE` は `Maze` では使わない（D17）ので、迷路生成クラスでは確かめられない。D8 で迷路生成クラスに任せたのは「迷路として成り立つ値か」なので、出力先の確認を config 側に置いても D8 とぶつからない。
- config のパスを知っているのは `validate_config` なので、そこから `check_value_file` に渡すのが一番近い。

**影響**

- `check_value_file` は value の型のほかに、`OUTPUT_FILE` も見るようになる。D7 の説明と表を書き換えた。
- `OUTPUT_FILE` と config のパスは、どちらもカレントディレクトリから解釈する（config ファイルのあるディレクトリからではない）。
- 出力先に書き込めるか（権限、親ディレクトリがあるか）はここでは確かめない（未決事項）。

**変更**

- 2026-10-17：config のパースをパッケージの外に戻したのに合わせて（D17）、理由の「`OUTPUT_FILE` は `Maze` では使わない」の参照先を D14 から D17 に書き換えた。決定は変えていない。

**関連**：D7、D8、D14、D17

### D17. config のパースをパッケージの外（`a_maze_ing.py`）に戻し、`Maze.from_config` をなくす

**状態**：決定（2026-10-17）

**決定**

- config のパース（`ConfigError`・`Config`・`validate_config` と、その中で呼ぶ3段階の関数）を `a_maze_ing.py` の中に置き、`mazegen/config_parse.py` は消す。処理の中身は D7・D16 のまま変えない。
- `Maze.from_config` と `Maze.output_file` をなくす。`Maze` は値を1つずつ渡して作る形だけにする。
- `ConfigError` は `a_maze_ing.py` で定義し、`Exception` を直接継承する。`MazeError` のサブクラスにはしない。
- `mazegen` の公開名は `Maze`・`MazeError` の2つにする（`__init__.py`）。
- `a_maze_ing.py` の `main` は、`validate_config` が返した `Config` のメンバを1つずつ `Maze(...)` に渡す。`OUTPUT_FILE` は `Maze` に渡さず、書き出すときに `config.output_file` を使う。

**理由**

- D14 で config をパッケージに入れたのは、config のパースが `a_maze_ing.py` の外にあるとライブコーディングのときによくない、という ynishiuc との話からだった。しかし ynishiuc のプルリクでは、`run_viewer` が `a_maze_ing.py` の中にない設計になっている。ビジュアライズを `a_maze_ing.py` の外に置いてよいなら、config のパースもパッケージに入れなくてよい。
- パースは `a_maze_ing.py` の中に置くので、`a_maze_ing.py` の外にあるという心配もなくなる。`Maze` は config を import しないので、D14 の理由1つ目（wheel を別の環境に入れると `import mazegen` が `ModuleNotFoundError` になる）も起きない。
- config のパスから作ると `OUTPUT_FILE` が必須キーになるので、出力ファイルが要らないエンドユーザーも config ファイルに書かなければならない。
- `OUTPUT_FILE` は `.txt` に限っている（D16。`.py` などを上書きさせないため）。エンドユーザーは、使わない `.txt` ファイルを指定しなければならず使いづらい。
- 値を1つずつ渡して作るときは `output_file` が要らないのに、config のパスから作るときは必須になる。作り方によって必要な値が変わる仕様は、設計として納得しにくい。
- ファイルのパースには既存のパッケージがいろいろあるので、エンドユーザーにはそれを使ってもらえばよい。

**影響**

- D14 は廃止。D14 の影響に残していた「design.md の構成の概要・D1・D4 を書き換える」は要らなくなる。design.md はもともと「設定ファイルのパースはパッケージの外」なので、そのままでよい。
- `mazegen/errors.py` は `MazeError` だけになる。循環 import を避けるという分けた理由はなくなったが、ファイルは残す。
- `main` は `ConfigError` と `MazeError` を別々に捕まえる。互いにサブクラスではないので、`except` の順番は関係ない。
- `mazegen/USAGE.md` から `from_config`・`output_file`・`ConfigError` と「設定ファイル」の節を外した。config ファイルの形式は、パッケージではなく `a_maze_ing.py` の説明として README に書く（まだ書いていない）。
- config のパースがパッケージの外に戻ったので、D1 のとおり Pydantic を使うこともできる。今は dataclass のまま。

**関連**：D1、D4、D6、D7、D14、D16

## 迷路生成クラス

### D9. 再生成は表示側が持つ迷路生成クラスのインスタンスから行い、迷路生成クラスはできるだけ閉じた設計にする

**状態**：決定（2026-10-09）

**決定**

- 表示側（ビジュアライズ）は迷路生成クラスのインスタンスを持ち、再生成のたびにそのインスタンスのメソッドを呼んで迷路データを受け取る。
- 迷路生成クラスはできるだけ閉じた設計にする。外から使うのは生成のメソッドなど最小限にし、中の状態は外から触らせない。

**理由**

- 表示中のコマンドで迷路を再生成する必要がある（D3）。そのため表示側が迷路生成クラスのインスタンスを作って持ち、そのインスタンスから再生成してもらうしかない。
- インスタンスを表示側に渡す以上、外から使える部分が多いと、表示側が中の状態に依存したり書き換えたりできてしまう。

**影響**

- 外から使わない属性やメソッドは `_` 始まりの名前にして、公開するものと分ける。

**関連**：D3、D10、design.md の未決事項「シードを指定したときの再生成」（インスタンスが `random.Random(seed)` を持ち続ける案は、この設計と合う）

### D10. 迷路を解く処理は迷路生成クラスに入れず、パッケージ内の `solve` 関数として呼び出す

**状態**：廃止（→ D12）

**決定**

- 迷路生成クラスに、迷路を解くメソッドは入れない。
- 解はパッケージ内の `solve` 関数に迷路データを渡して求める。

**理由**

- 迷路生成クラスの責務は迷路を生成することで、解くことは含めない。
- D2 の「解く用のファイルには関数だけを置く」とも揃う。

**影響**

- 再生成の流れは D3 のとおり：表示側が生成のメソッドを呼ぶ → 迷路データ → `solve` → 表示。
- パッケージの使い方のドキュメントには、`solve` の呼び方も書く（D2）。

**関連**：D2、D3、D9

### D12. 解は `Maze.solve()` で返す。`Maze` が中で `solve` 関数を呼び、迷路生成クラスは解かない

**状態**：決定（2026-10-14）、更新（2026-10-15）

**決定**

- 利用側は、`Maze` のインスタンスの `solve()` を呼んで解を受け取る。`solve` 関数はパッケージの外に公開しない。
- 解は `Maze.generate()` の中で求める。新しい迷路データ（`entry`・`exit`・`grid`）を `solver.solve` に渡し、返ってきた解を `grid` と一緒にメンバに持つ。
- `grid` と解は、新しい `grid` が解けてからまとめて置き換える。
- `Maze.solve()` は持っている解を返すだけで、`solver.solve` は呼ばない。
- 迷路生成クラス（`MazeGenerator`）には、引き続き解くメソッドを入れない。
- `solver.solve` が投げる `ValueError` は、`Maze.generate()` で `MazeError` に変換してから外に出す。

**理由**

- 利用側は迷路データを自分で組み立てずに、`Maze` が持っている迷路をそのまま解ける。`grid` はコピーしか返さないので、利用側が書き換えた迷路を解く場面もない。
- 迷路が変わるのは `generate()` のときだけなので、解もそのときに1回求めれば足りる。`solve()` を何度呼んでも、同じ迷路を解き直さない。
- 解けない迷路は、インスタンスを作るときや再生成のときにエラーになる。`solve()` は例外を投げないので、利用側は `solve()` を呼ぶ前に解けない迷路に気づける。
- 新しい `grid` が解けなかったときは、前の迷路と解がそのまま残る。`grid` と解が食い違う状態にならない。
- 解く処理は `solver.py` の関数のまま残るので、D2 の「解く用のファイルには関数だけを置く」は変わらない。
- 迷路生成クラスの責務は生成だけ、という D10 の理由もそのまま保てる。
- 利用側が捕まえる例外を `MazeError` の1つにそろえられる。

**影響**

- 再生成の流れ：表示側が `Maze.generate()` を呼ぶ → `Maze.grid` と `Maze.solve()` → 表示。D3 の「迷路データを解く用の関数に渡す」部分は `Maze.generate()` の中に入る。
- `Maze.__init__` は最後に `generate()` を呼ぶので、インスタンスを作った時点で解が入っている。解けない迷路なら `Maze(...)` が `MazeError` を投げる。
- `solve` 関数はパッケージの公開名に入れない。公開名は D17 のとおり `Maze`・`MazeError` の2つ（`__init__.py`）。
- パッケージの使い方のドキュメントには、`solve` 関数ではなく `Maze.solve()` の呼び方を書く（D2）。

**変更**

- 2026-10-15：解を求めるタイミングを、`Maze.solve()` を呼んだときから `Maze.generate()` の中に移した。決定の2つ目〜4つ目と6つ目（`ValueError` を変換する場所）を書き換え、理由の2つ目〜4つ目と影響の2つ目を足した。解を `Maze.solve()` で返すこと、`MazeGenerator` が解かないことは変えていない。
- 2026-10-15：D14 で `ConfigError` を公開したのに合わせて、影響の「公開名は `Maze` と `MazeError` だけになる」を書き換えた。決定は変えていない。
- 2026-10-17：D17 で `from_config` をなくし `ConfigError` を公開しなくなったのに合わせて、影響の2つ目から `Maze.from_config` を消し、公開名を `Maze`・`MazeError` の2つに書き換えた。決定は変えていない。

**関連**：D2、D3、D9、D10、D14、D17

### D13. 値の確認は maze_generator.py の非公開関数にし、maze_validate.py には型の確認だけを残す

**状態**：決定（2026-10-14）

**決定**

- 迷路として成り立つ値かの確認は、maze_generator.py のファイル直下に `_check_arg_values` として置き、`MazeGenerator.__init__` から呼ぶ。補助関数の `_check_in_maze` も一緒に移す。
- `_check_arg_values` は `MazeGenerator` のメソッドにはしない。
- 型の確認（`check_arg_types` とその補助関数）は maze_validate.py に残し、`Maze.__init__` から呼ぶ。

**理由**

- 2つの関数は補助関数を1つも共有していない。呼び出し元（`Maze` と `MazeGenerator`）も、投げる例外（`TypeError` と `ValueError`）も別。同じファイルに置く理由は「どちらも引数の確認」という分類だけだった。
- 値の確認で見ること（迷路の範囲内か、`ENTRY` と `EXIT` が同じでないか、"42" に重なっていないか）は迷路のルールで、生成側が持つべき知識。"42" の位置を返す `pattern_cells` も、maze_generator.py ですでに使っている。
- maze_generator.py の中でしか使わないので、`_` 始まりにして公開範囲を狭められる（D9）。
- メソッドにしても `self` を使わない。ファイル直下の非公開関数 `_init_grid` と同じ書き方にそろえる。
- 型の確認は補助関数が4つあり、maze.py に入れると公開クラスのファイルが読みにくくなるので、別ファイルのままにする。

**影響**

- 「型を確認してから値を確認する」順番は、`Maze.__init__` が `check_arg_types` を呼んでから `MazeGenerator` を作ることで守る。値の確認は値を比べたり分解したりするので、型が正しくないと正しく動かない。順番の説明は maze_validate.py の冒頭と、`Maze.__init__`・`MazeGenerator`・`_check_arg_values` の docstring に書く。
- maze_validate.py は型の確認だけのファイルになり、`pattern_ft` を import しなくなる。

**関連**：D8、D9、D11

### D15. 不完全迷路の条件は `make_imperfect` の中で確かめ、満たせなければ作り直さずに `ValueError` を投げる

**状態**：決定（2026-10-16）

**決定**

- 不完全迷路（`PERFECT=False`）の条件は、`_check_arg_values` ではなく imperfect_mazegen.py の `make_imperfect` の中で確かめる。
  - 壁を開ける前に、`loop_capacity` が `MIN_LOOPS` より少なければ `ValueError` を投げる。引っかかるのは1列・1行と2×2だけ。
  - 壁を開けたあとに、ループが `MIN_LOOPS` より少ないか、行き止まりが `MAX_DEAD_ENDS` より多ければ `ValueError` を投げる。
- 条件を満たせなくても、迷路を作り直さない。旧 generator.py の「最大64回作り直す」はやめる。
- 投げる例外は `MazeError` ではなく `ValueError` にする。`MazeError` に変えるのは `Maze`。

**理由**

- どちらの確認も不完全迷路のときにしか要らない。使う `MIN_LOOPS`・`loop_capacity`・`count_loops_and_dead_ends` も imperfect_mazegen.py にあるので、`MazeGenerator` はこれらを知らなくて済む。
- `Maze.__init__` は最後に `generate()` を呼ぶ（D12）ので、`make_imperfect` の中で確かめても、大きさのエラーは `Maze(...)` を作った時点で出る。`_check_arg_values` で確かめるのとタイミングは変わらない。
- `make_imperfect` は入口を知らず、`make_perfect` も呼ばない。中で作り直すとしても、同じ完全迷路に壁を開け直すことしかできない。
- 30×30 までの大きさを、入口をランダムにして 12,600 回試したところ、壁を開けたあとの確認に引っかかったのは0回だった。作り直しのコードを書いても通る場面がなく、確かめられない。
- 中の部品（maze_generator・solver・maze_validate）は Python の例外を投げ、`MazeError` に変えるのは `Maze` だけ、という今の分け方（D12・D13）にそろえる。imperfect_mazegen.py は errors.py を import しなくて済む。

**影響**

- 迷路として成り立つ値の確認は `_check_arg_values` にまとめる（D13）が、「不完全迷路にできる大きさか」だけはその例外になる。`_check_arg_values` は今までどおり `perfect` を確かめない。
- `MazeGenerator.generate()` は、`perfect` が `False` のとき `make_perfect` のあとに `make_imperfect` を呼ぶ。
- 壁を開けたあとの確認に引っかかったときは、seed を変えてもらうメッセージにする。`Maze` は解けた grid だけを受け取る（D12）ので、再生成で失敗しても前の迷路はそのまま残る。
- `Maze.generate()` は、`self._generator.generate()` が投げる `ValueError` も `MazeError` に変える。`Maze.__init__` は `generate()` を呼ぶだけで、例外を包み直さない。
- USAGE.md の説明も、作り直さない形に直す。

**変更**

- 2026-10-17：`Maze.generate()` で `ValueError` を `MazeError` に変えるようにしたので、影響の4つ目から「まだ変えていない」を消し、`__init__` が包み直さないことを足した。決定は変えていない。

**関連**：D8、D12、D13

## 未決事項

### config

- `ConfigError` をエラーの種類ごとのサブクラスに分けるか（呼び出し元では親の `ConfigError` を捕まえるので、D7 とは両立する）。
- `OUTPUT_FILE` に書き込めるか（権限、親ディレクトリがあるか）を、書き出す前に `check_value_file` で確かめるか。確かめても、書き出すときの `OSError` は呼び出し元で捕まえる必要がある（D16）。
