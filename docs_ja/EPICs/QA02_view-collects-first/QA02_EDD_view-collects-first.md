# EDD: view-collects-first

QA02。`view` が一覧を開く前に新しいゲームを取り込み、無いレポートを作り、対戦が進行中の間は何も取り込まない。ゲームのフォルダにあるこのツールのログかリプレイファイルが、5秒間見ている間に変化したら、対戦が進行中とする。要件は `docs/EPICs/QA02_view-collects-first/QA02_PRD_view-collects-first.md` にある。

---

## 1. 要件の参照

| ID | この EDD が担う範囲 |
|---|---|
| US-1 | 全部(AC-1-1〜AC-1-5) |
| US-2 | 全部(AC-2-1〜AC-2-3) |
| US-3 | 全部(AC-3-1〜AC-3-5) |
| US-4 | 全部(AC-4-1) |

---

## 2. 変更の方針

- 関数 `collect_and_build()` を1つ足す。いま `main()` の `collect` の分岐にある取り込みの手順を持ち、先頭に対戦が進行中かの判定を置く。`collect()` の後に、`paired_logs()` の各ログのうち `reports/` にページと要約がそろっていないものの `build()` を呼び、`build()` が失敗しても止まらず1行で知らせる。`collect` と `view` の両方がこれを呼ぶ。
- `game_in_progress()` を足す。補助の `_watched_state()`、定数 `CHECK_SECONDS = 5` と `MAC` も足す。このツールのログとリプレイファイルの大きさと更新時刻を1秒ずつ見て、最初の変化で見るのをやめる。見ているファイルが消えた時も変化と見なす。もともと読めないファイルは見る対象から外す。`_game_running()` は、macOSだけで、見る必要があるかを決めるために使う。
- `view` は標準出力を標準エラーに向けてこれを呼び、標準出力を1行に保つ。
- `logfile.py` に `first_header(ints)` を足し、`is_our_log()` と `collect()` の先頭で使う。対戦の途中で始まるログを、最初のヘッダから後の対戦だけ取り込む(ADR-0006 DP-06)。
- 触らないもの: `check_mod()`、`build()`、`build_index()`、`rebuild`、各コマンドの引数、`collect` の表示の文言(対戦の途中で始まるログの1行を除く)。`collect()` で変えるのは先頭だけで、上の2か所である。
- リスク: 一時停止中の対戦と開始直後の対戦はファイルが変化しないので、進行中と判定できず、その対戦の続きは `logs/raw/` に残る。アプリの起動判定は macOS だけで確かめているので、macOS 以外では使わない。ゲームのユーザフォルダが見つからない環境では `view` がエラーで終わる(いずれも ADR-0006 の結果の節)。

---

## 3. 影響範囲

- `src/aoe2_recap/cli.py`: `build_index()` の後、`main()` の前に `CHECK_SECONDS`、`MAC`、`_watched_state()`、`game_in_progress()`、`collect_and_build()` を足す。`main()` の `collect` と `view` の分岐を変える。`import contextlib` を足す。`is_our_log()` と `collect()` の先頭(対戦の途中で始まるログの1行)を変える。
- `src/aoe2_recap/logfile.py`: `first_header()` を足す。
- `tests/commands/test_cli.py`: QA02 のテストを足す。fixture `user` で `_game_running` と `MAC` を固定する。
- `README.md`、`README_ja.md`、`docs/architecture.md`、`docs_ja/architecture.md`: 新しい振る舞いを書く。

新しいモジュールも新しい依存も無い。

---

## 4. 公開 I/F の変更

- `logfile.first_header(ints) -> int | None`
    - `ints` の記録を先頭から読み、最初のヘッダの記録(種別 `HEADER`、番号0)の位置を返す。無い時、またはヘッダの前で未知の種別や途中で切れた記録に当たった時は `None` を返す。
- `is_our_log(path) -> bool`
    - 先頭がヘッダ(種別0)で、バージョンが1〜100、プレイヤー数が1〜8なら `True`。先頭がtickかNEWの記録で、`first_header()`が完全な記録の先にヘッダを見つけ、そのヘッダのバージョン、プレイヤー数、マップの大きさ(幅と高さが1〜1024)がもっともらしく、その直後に個数0のtickの記録がある時も`True`(スクリプトはこの2つを一緒に書く)。12バイトに満たないファイル、ヘッダの無いファイル、そのほかのファイルは `False`。
- `_watched_state() -> dict | None`
    - `profile/` のこのツールのログと `savegame/` のリプレイファイルについて、ファイル名ごとに大きさと更新時刻(`st_size`、`st_mtime_ns`)を返す。このツールのログが無ければ`None`。読む時に`OSError`が起きたファイルは外す。そのため、読めないままのファイルは変化にならず、消えたファイルは変化になる。
- `game_in_progress() -> bool`
    - 対戦がいま進行中かを判定する。定数: `CHECK_SECONDS = 5`、`MAC = sys.platform == 'darwin'`。
    - macOS(`MAC`)では、最初にアプリが起動しているか(`_game_running()`)をprintする。起動していなければ`Age of Empires II is not running`をprintし、見ずに`False`を返す。起動していれば`Age of Empires II is running`をprintする。macOS以外ではこの行をprintせず、`_game_running()`も呼ばない。
    - `profile/`にこのツールのログが無い(`_watched_state()`が`None`)とき: 見ずに`False`を返す。
    - それ以外は、`Checking whether a game is in progress` を print したうえで、最大 `CHECK_SECONDS` 回、`time.sleep(1)` を呼び、点を1つ print し、`_watched_state()` を最初の状態と比べる。最初に変化があった時点で行を閉じて `True` を返す。変化が無ければ行を閉じて `False` を返す。最初の`_watched_state()`が`None`(ログが無い)なら、見ずに`False`を返す。
    - macOS以外: アプリの起動判定は未検証なので使わず、フォルダにログがあれば必ず見る。
    - 表示は標準出力(`view` では出力が標準エラーに向く)。例外: 見ているファイルの`OSError`は上のとおり`_watched_state()`の中で扱う。ほかは捕まえない。
- `collect_and_build() -> bool`
    - 先頭で `game_in_progress()` を呼ぶ。`True` なら `Not collecting: a game is in progress. Run again after the game ends` を print して `False` を返す。`check_mod()` は呼ばず、ファイルを動かさず、レポートも作らない。
    - 進行中でなければ `check_mod()` と `collect()` を呼び、続けて `paired_logs()`(`logs/` にあり、リプレイファイルがそろっているログ。古い順)の各ログのうち `reports/{stem}.html` か `reports/{stem}.json` が無いものの `build()` を呼び、`True` を返す。
    - `build()` が `Exception` を送出したら、`Could not build the report of {ログのファイル名}: {例外の型}: {メッセージ}` を print して次のログに進む。失敗は覚えないので、次の呼び出しでまた試す。
    - 表示は標準出力。出力先を引数で受けない。
    - 例外: 捕まえるのは `build()` の `Exception` だけ。`check_mod()`、`collect()`、`user_dir()` の例外と `SystemExit` は、現行の `collect` と同じくそのまま伝わる。
- `paired_logs()`: 変更なし。`rebuild` は各ログの `build()` を、例外を捕まえずに呼び続ける。
- `main()` の `collect`: `if collect_and_build(): print(f'List: {build_index()} (open it with: aoe2-recap view)')`。対戦が進行中の間は一覧を作らず、終了コードは 0。
- `main()` の `view`(引数は変えない。`--no-open` のみ): `contextlib.redirect_stdout(sys.stderr)` の中で `collect_and_build()` と `index = build_index()` を呼ぶ(対戦が進行中でも一覧は作り直す)。外で `index` を標準出力に出し、`--no-open` でなければ `webbrowser.open(index.as_uri())` を呼ぶ。
- `collect()`: `profile/` にある、`is_our_log()` が受け入れるログごとに、`first_header(ints)` が0でなければ `{ファイル名} starts in the middle of a game. That part is not collected; it is kept in logs/raw/` を print し、あとは従来どおり進む(最初のヘッダから後の対戦を取り込み、元のファイルを `logs/raw/` へ移す)。対戦が進行中かは調べない。
- `check_mod()`、`build()`、`build_index()`: 変更なし。

---

## 5. 考慮事項

- エラー時の振る舞い: レポートを作れない対戦は1行で知らせ、`view` も `collect` も止めない。`view` は一覧を作り直して開く。`check_mod()` と `collect()` の失敗、ゲームのユーザフォルダが見つからない時の終了は、これまでどおり止まる(ADR-0006 DP-05)。失敗が続く対戦は、実行のたびに試され、知らされる。
- 移行と互換性: `collect` の表示の文言と出力先は変わらない。`view --no-open` は標準出力にパスだけを出す(E01 AC-4-3)。
- セキュリティ: 対戦が進行中の間はゲームのフォルダに書かない(ADR-0005、ADR-0006)。
- 所要時間: フォルダにログがあり、アプリが起動中の時(macOS 以外では常に)、`view` も `collect` も、変化で早く終わらない限り5秒かかる。確認は全マップのログをまとめて見るので、1つでも変化していれば何も取り込まない。
- 既知の穴: 一時停止中の対戦(ゲームのウィンドウが背面に回って止まっている対戦を含む)と、対戦の開始直後(約20秒)はファイルが変化しない。その時に取り込むとログが移動され、その対戦の続きは先頭の目印(ヘッダ)の無い新しいファイルに書かれる。その部分はレポートにならず `logs/raw/` に残る。同じマップの以後の対戦は同じファイルに書かれ、取り込まれる(実機では未確認)。README で、その間は実行しないよう伝える。

---

## 6. テストの方針

テストはすべて `_game_running` を `monkeypatch` で固定し、開発機でゲームが動いているかに結果が左右されないようにする。fixture `user` で `False` に固定し、見るケースだけ `True` に差し替える。fixture `user` は `MAC` も `True` に固定し、テストを動かす OS に結果が左右されないようにする。テストは `time.sleep` を差し替えて実際には待たない。対戦の進行は、待つたびにログ(またはリプレイファイル)へ追記する関数で表す。`_playing` がログへの追記でこれを行い、`_idle` は、ゲームは起動しているが何も書かれない状態である。docstring に基準を `QA02 AC-n-m` の形で書く。

| AC | 確かめ方 | 主な観点 |
|---|---|---|
| AC-1-1 | ユニット | `check_mod`、`collect`、`paired_logs`、`build`、`build_index`、`webbrowser.open` を記録用に差し替え、呼び出し順が要件どおりであること。`collect()` の失敗は捕まえず、一覧は作り直されも開かれもしない。 |
| AC-1-2 | ユニット | `view --no-open` でログが `logs/` に入りレポートができる。`webbrowser.open` は呼ばれない。取り込みを省くオプションを引数の解析が受け付けない。 |
| AC-1-3 | ユニット | `capsys` で、`view --no-open` の標準出力が一覧のパス1行だけで、`Collected:` と `No logs to collect` が標準エラーに出る。 |
| AC-1-4 | ユニット | 取り込み済みの2つの対戦のうち、ページと要約がそろっているものと無いもの: 今回取り込んでいなくても、無い方だけが作られる。ページだけあって要約が無い対戦は作られる。 |
| AC-1-5 | ユニット | ある対戦で `build()` が例外を送出する: その行が標準エラーに出て、もう1つの対戦が作られ、標準出力はパスで、ブラウザが開かれる。1回だけ失敗する `build()` で `collect` を2回実行すると、2回目で作られ、その行は1回だけ出る。 |
| AC-2-1 | ユニット | `collect` でログが取り込まれ、レポートと一覧ができ、経過と `List:` の行が標準出力に出る。既存の `collect` のテストが通り続ける。 |
| AC-2-2 | ユニット | `collect_and_build` を差し替え、`collect` と `view` の両方がそれを呼ぶ。 |
| AC-2-3 | ユニット | 対戦の続きで始まり、その後にヘッダがあるログ: `collect()` がヘッダから後の対戦を取り込み、`starts in the middle of a game` の行を出し、元のファイルを丸ごと `logs/raw/` に残す。ヘッダの無いファイルはゲームのフォルダに残り、`No logs to collect` が出る。ヘッダより前の部分は、このツールのどの記録で始まってもよい(tick、または走査中に書かれるNEWの記録)。先頭がヘッダでなく、完全な記録の先にもっともらしいヘッダも無いファイルは、`is_our_log()`が受け付けない。 |
| AC-3-1 | ユニット | 進行中(`_playing`)に `collect` が旨を標準出力に出す。profile のログは動かず、`logs/` に何も増えず、レポートも `index.html` もできない。 |
| AC-3-2 | ユニット | 進行中(`_playing`)に `view` が旨を標準エラーに出し、profile のログは動かず、一覧を作り直して `webbrowser.open` を呼ぶ。`--no-open` では標準出力がパス1行。 |
| AC-3-3 | ユニット | 最初の待ちでログが伸びると、`game_in_progress()` は待ち1回、点1つで `True` を返す。変化が無い場合(`_idle`)は、1秒の待ちが `CHECK_SECONDS` 回、`Checking whether a game is in progress` の後に同じ数の点が出て、ログが取り込まれる。`view` ではその行が標準エラーに出て、標準出力はパスだけ。リプレイファイルが伸びた場合も取り込まれない。 |
| AC-3-4 | ユニット | アプリが起動していない: 待たず、`Age of Empires II is not running` の行が出て、ログが取り込まれる。アプリが起動中でログが無い: 待たず、`Age of Empires II is running` の後に `No logs to collect` が出る。macOS 以外(`MAC` を `False` にし、`_game_running` は呼ばれたらテストが失敗するようにする): ログを `CHECK_SECONDS` 回の待ちで見る。 |
| AC-3-5 | ユニット | 最初の待ちで、見ているリプレイファイルが消える: 進行中と判定し、何も取り込まず、エラーも起きない。前も後も読めないリプレイファイル(リンク先の無いリンク): 変化にならず、ログが取り込まれる。 |
| AC-4-1 | 人が確認 | 4つの文書を読んで確かめる。テストは書かない。 |

既存の `test_view_no_open_only_prints_the_path`(E01 AC-4-3)と `test_view_opens_the_list_in_the_browser` は、`_game_running` の固定だけで通る見込み。通らなければ、直す前に理由を確かめる。

---

## 8. 判断の参照

| 判断 | 参照先 |
|---|---|
| 対戦が進行中の間は取り込まない(ログとリプレイファイルを5秒見て判定する)。`collect` は、対戦の途中で始まるログの対戦も取り込む点を除いて変えない。`view` の経過は標準エラー。`--no-open` でも取り込む。レポート作成の失敗は1行で知らせ、残りを作り、無いレポートは実行のたびに試す(DP-01〜DP-06) | `docs/ADR/ADR-0006_view-collects-first.md` |
| ゲームのフォルダに書くのはツール自身のファイルだけ | ADR-0005 |

---

## 9. 影響範囲(永続文書)

| 永続文書 | 影響 |
|---|---|
| `architecture.md`(地図) | 変更あり: `view` と `collect` の説明を新しい振る舞いと対戦が進行中かの判定に合わせる(`docs_ja/architecture.md` も)。 |
| `README.md`(地図) | 変更あり: 使い方から `collect` の手順を外し、コマンド表に `view` が先に取り込むことを書く(`README_ja.md` も)。 |
| 作業項目 PRD | なし: PRD がすでにこの振る舞いを書いている。 |
