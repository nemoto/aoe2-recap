# EDD: view-collects-first

QA02。`view` が一覧を開く前に新しいゲームを取り込んでレポートを作り、対戦が進行中の間は何も取り込まない。ゲームのフォルダにあるこのツールのログかリプレイファイルが、5秒間見ている間に変化したら、対戦が進行中とする。要件は `docs/EPICs/QA02_view-collects-first/QA02_PRD_view-collects-first.md` にある。

---

## 1. 要件の参照

| ID | この EDD が担う範囲 |
|---|---|
| US-1 | 全部(AC-1-1〜AC-1-3) |
| US-2 | 全部(AC-2-1、AC-2-2) |
| US-3 | 全部(AC-3-1〜AC-3-4) |
| US-4 | 全部(AC-4-1) |

---

## 2. 変更の方針

- 関数 `collect_and_build()` を1つ足す。いま `main()` の `collect` の分岐にある取り込みの手順を持ち、先頭に対戦が進行中かの判定を置く。`collect` と `view` の両方がこれを呼ぶ。
- `game_in_progress()` を足す。補助の `_our_logs()` と `_watched_state()`、定数 `CHECK_SECONDS = 5` も足す。このツールのログとリプレイファイルの大きさと更新時刻を1秒ずつ見て、最初の変化で見るのをやめる。`_game_running()` は、見る必要があるかを決めるためだけに使う。
- `view` は標準出力を標準エラーに向けてこれを呼び、標準出力を1行に保つ。
- 触らないもの: `collect()`、`check_mod()`、`build()`、`build_index()`、各コマンドの引数、`collect` の表示の文言。
- リスク: 一時停止中の対戦と開始直後の対戦はファイルが変化しないので、進行中と判定できない。アプリの起動判定は Windows で未検証なので使わない。ゲームのユーザフォルダが見つからない環境では `view` がエラーで終わる(いずれも ADR-0006 の結果の節)。

---

## 3. 影響範囲

- `src/aoe2_recap/cli.py`: `build_index()` の後、`main()` の前に `CHECK_SECONDS`、`_our_logs()`、`_watched_state()`、`game_in_progress()`、`collect_and_build()` を足す。`main()` の `collect` と `view` の分岐を変える。`import contextlib` を足す。
- `tests/commands/test_cli.py`: QA02 のテストを足す。fixture `user` で `_game_running` を固定する。
- `README.md`、`README_ja.md`、`docs/architecture.md`、`docs_ja/architecture.md`: 新しい振る舞いを書く。

新しいモジュールも新しい依存も無い。

---

## 4. 公開 I/F の変更

- `game_in_progress() -> bool`
    - 対戦がいま進行中かを判定する。定数: `CHECK_SECONDS = 5`。
    - Windows 以外でアプリが起動していない(`_game_running()` が偽)とき: `The game is not running` を print し、見ずに `False` を返す。
    - アプリが起動中(または Windows)で、`profile/` にこのツールのログが無い(`_our_logs()` が空)とき: `The game is running, but there is no log to check` を print し、見ずに `False` を返す。Windows ではこの場合は何も print しない。
    - それ以外は、ログ(`profile/` のこのツールの `*.xsdat`)とリプレイファイル(`savegame/*.aoe2record`)の大きさと更新時刻を取り、`Checking whether a game is in progress` を print したうえで、`CHECK_SECONDS` 回、`time.sleep(1)` を呼び、点を1つ print し、最初の状態と比べる。最初に変化があった時点で行を閉じて `True` を返す。変化が無ければ行を閉じて `False` を返す。
    - Windows: アプリの起動判定は未検証なので使わず、フォルダにログがあれば必ず見る。
    - 表示は標準出力(`view` では出力が標準エラーに向く)。例外: 新しく捕まえるものは無い。
- `collect_and_build() -> bool`
    - 先頭で `game_in_progress()` を呼ぶ。`True` なら `Not collecting: a game is in progress. Run again after the game ends` を print して `False` を返す。`check_mod()` は呼ばず、ファイルを動かさず、レポートも作らない。
    - 進行中でなければ `check_mod()`、`collect()`、取り込んだログごとの `build()` を呼び、`True` を返す。
    - 表示は標準出力。出力先を引数で受けない。
    - 例外: 新しく捕まえるものは無い。`check_mod()`、`collect()`、`build()`、`user_dir()` の例外と `SystemExit` は、現行の `collect` と同じくそのまま伝わる。
- `main()` の `collect`: `if collect_and_build(): print(f'List: {build_index()} (open it with: aoe2-recap view)')`。対戦が進行中の間は一覧を作らず、終了コードは 0。
- `main()` の `view`(引数は変えない。`--no-open` のみ): `contextlib.redirect_stdout(sys.stderr)` の中で `collect_and_build()` と `index = build_index()` を呼ぶ(対戦が進行中でも一覧は作り直す)。外で `index` を標準出力に出し、`--no-open` でなければ `webbrowser.open(index.as_uri())` を呼ぶ。
- `collect()`、`check_mod()`、`build()`、`build_index()`: 変更なし。`collect()` は対戦が進行中かを調べない。

---

## 5. 考慮事項

- エラー時の振る舞い: `collect_and_build()` の中の失敗は、現行の `collect` と同じく `view` を止める。一覧は開かない(ADR-0006 DP-05)。
- 移行と互換性: `collect` の表示の文言と出力先は変わらない。`view --no-open` は標準出力にパスだけを出す(E01 AC-4-3)。
- セキュリティ: 対戦が進行中の間はゲームのフォルダに書かない(ADR-0005、ADR-0006)。
- 所要時間: アプリが起動中でフォルダにログがある時、`view` も `collect` も、変化で早く終わらない限り5秒かかる。確認は全マップのログをまとめて見るので、1つでも変化していれば何も取り込まない。
- 既知の穴: 一時停止中の対戦と、対戦の開始直後(約20秒)はファイルが変化しない。その時に取り込むとログが移動され、その対戦の続きは先頭の目印(ヘッダ)の無いファイルに書かれる(実機では未確認)。README で、その間は実行しないよう伝える。

---

## 6. テストの方針

テストはすべて `_game_running` を `monkeypatch` で固定し、開発機でゲームが動いているかに結果が左右されないようにする。fixture `user` で `False` に固定し、見るケースだけ `True` に差し替える。テストは `time.sleep` を差し替えて実際には待たない。対戦の進行は、待つたびにログ(またはリプレイファイル)へ追記する関数で表す。`_playing` がログへの追記でこれを行い、`_idle` は、ゲームは起動しているが何も書かれない状態である。docstring に基準を `QA02 AC-n-m` の形で書く。

| AC | 確かめ方 | 主な観点 |
|---|---|---|
| AC-1-1 | ユニット | `check_mod`、`collect`、`build`、`build_index`、`webbrowser.open` を記録用に差し替え、呼び出し順が要件どおりであること。 |
| AC-1-2 | ユニット | `view --no-open` でログが `logs/` に入りレポートができる。`webbrowser.open` は呼ばれない。取り込みを省くオプションを引数の解析が受け付けない。 |
| AC-1-3 | ユニット | `capsys` で、`view --no-open` の標準出力が一覧のパス1行だけで、`Collected:` と `No logs to collect` が標準エラーに出る。 |
| AC-2-1 | ユニット | `collect` でログが取り込まれ、レポートと一覧ができ、経過と `List:` の行が標準出力に出る。既存の `collect` のテストが通り続ける。 |
| AC-2-2 | ユニット | `collect_and_build` を差し替え、`collect` と `view` の両方がそれを呼ぶ。 |
| AC-3-1 | ユニット | 進行中(`_playing`)に `collect` が旨を標準出力に出す。profile のログは動かず、`logs/` に何も増えず、レポートも `index.html` もできない。 |
| AC-3-2 | ユニット | 進行中(`_playing`)に `view` が旨を標準エラーに出し、profile のログは動かず、一覧を作り直して `webbrowser.open` を呼ぶ。`--no-open` では標準出力がパス1行。 |
| AC-3-3 | ユニット | 最初の待ちでログが伸びると、`game_in_progress()` は待ち1回、点1つで `True` を返す。変化が無い場合(`_idle`)は、1秒の待ちが `CHECK_SECONDS` 回、`Checking whether a game is in progress` の後に同じ数の点が出て、ログが取り込まれる。`view` ではその行が標準エラーに出て、標準出力はパスだけ。リプレイファイルが伸びた場合も取り込まれない。 |
| AC-3-4 | ユニット | アプリが起動していない: 待たず、`The game is not running` の行が出て、ログが取り込まれる。アプリが起動中でログが無い: 待たず、`The game is running, but there is no log to check` の後に `No logs to collect` が出る。Windows(`WINDOWS` を `True` にし、`_game_running` は呼ばれたらテストが失敗するようにする): ログを `CHECK_SECONDS` 回の待ちで見る。 |
| AC-4-1 | 人が確認 | 4つの文書を読んで確かめる。テストは書かない。 |

既存の `test_view_no_open_only_prints_the_path`(E01 AC-4-3)と `test_view_opens_the_list_in_the_browser` は、`_game_running` の固定だけで通る見込み。通らなければ、直す前に理由を確かめる。

---

## 8. 判断の参照

| 判断 | 参照先 |
|---|---|
| 対戦が進行中の間は取り込まない(ログとリプレイファイルを5秒見て判定する)。`collect` は変えない。`view` の経過は標準エラー。`--no-open` でも取り込む。失敗に新しい処理を足さない | `docs/ADR/ADR-0006_view-collects-first.md` |
| ゲームのフォルダに書くのはツール自身のファイルだけ | ADR-0005 |

---

## 9. 影響範囲(永続文書)

| 永続文書 | 影響 |
|---|---|
| `architecture.md`(地図) | 変更あり: `view` と `collect` の説明を新しい振る舞いと対戦が進行中かの判定に合わせる(`docs_ja/architecture.md` も)。 |
| `README.md`(地図) | 変更あり: 使い方から `collect` の手順を外し、コマンド表に `view` が先に取り込むことを書く(`README_ja.md` も)。 |
| 作業項目 PRD | なし: PRD がすでにこの振る舞いを書いている。 |
