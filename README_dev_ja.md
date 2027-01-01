# aoe2-recap 開発者向け

English: [README_dev.md](README_dev.md)

このツールの動作の仕組み、ソースからの実行、言語の追加、Windowsで確かめる点を説明します。使い方は[README_ja.md](README_ja.md)にあります。

---

## 動作の仕組み

1. **記録用MOD。** `aoe2-recap install`が、ゲーム本体のファイルからローカルのデータMOD「A2LOG Recorder」を作ります。中身は、ゲームの`dat/`フォルダの写しと、ゲームの`Effects.xs`の末尾に記録用スクリプト`a2log.xs`を足したものです。ゲームは、選ばれたデータMODの`Effects.xs`を、どの標準マップの対戦でも読み込みます。
2. **記録。** スクリプトは3秒ごとに、前回から変わったことを書き出します。新しいユニットと建物、位置、体力、ターゲット、消滅、プレイヤーの値です。出力は32ビット整数の列で、ゲームのユーザフォルダの`profile/<マップ名>.xsdat`に入ります。
3. **取り込み。** `aoe2-recap view`(または`collect`)が、そのファイルを対戦ごとに分け、ゲームが保存したリプレイファイル(`.aoe2record`)と対応づけて、両方をデータのフォルダへ写します。リプレイファイルからは、スクリプトが記録しないもの(地形、森、資源、プレイヤー名、文明)を取ります。
4. **分析。** 1つのログとそのリプレイファイルから、建物の状態、ユニットの軌跡、戦闘、できごと、1分ごとの時系列を計算します。
5. **ページ。** 結果をJSONとして、対戦ごとに1つのHTMLファイルへ埋め込みます。もう1つのページが全対戦の一覧です。ページはサーバを使わず、ネットワークから何も読み込みません。

```
game ── a2log.xs ──> profile/*.xsdat ─┐
game ──────────────> savegame/*.aoe2record ─┤ collect ──> logs/ ── analyze ──> reports/*.html
```

詳しくは[docs_ja/architecture.md](docs_ja/architecture.md)にあります。主な選択の理由は[docs_ja/ADR/](docs_ja/ADR/)にあります。

## ソースからの実行

```
git clone https://github.com/nemoto/aoe2-recap.git
cd aoe2-recap
uv run pytest
uv run aoe2-recap view
```

`uv run aoe2-recap …`は、作業中のフォルダのコードで動きます。`a2log.xs`を変えたら、ゲームを終了して`uv run aoe2-recap install`を実行します。分析やページのテンプレートを変えたら、`uv run aoe2-recap rebuild`を実行します。

`aoe2-recap dump FILE`は、ログファイルのあらましを表示します。

| パス | 内容 |
| :--- | :--- |
| `src/aoe2_recap/a2log.xs` | ゲームの中で動くスクリプト |
| `src/aoe2_recap/cli.py` | コマンド(設置、取り込み、ページの生成) |
| `src/aoe2_recap/logfile.py` | ログの形式 |
| `src/aoe2_recap/reader.py` | リプレイファイルの読み取り |
| `src/aoe2_recap/analyze.py` | ログとリプレイファイルからレポートのデータを作る |
| `src/aoe2_recap/power.py`、`costs.json` | レポートの勢力の指標と、その計算に使うユニットのコスト(aoe2techtreeプロジェクトのデータから作成、MITライセンス) |
| `src/aoe2_recap/names.py` | ユニット、建物、文明、マップの名前をゲームの文字列ファイルから引く |
| `src/aoe2_recap/i18n.py`、`locales/` | 言語ファイル |
| `src/aoe2_recap/report.html`、`index.html`、`i18n.js` | ページのテンプレート |
| `tests/` | テスト。各テストは、確かめている受入基準のIDをdocstringに書く |

---

## 多言語対応

ページに出る文字は2種類あり、出どころが違います。

- **ページ自体の文字**(見出し、ラベル、メッセージ)は、言語ファイル`src/aoe2_recap/locales/<コード>.json`から取ります。
- **ユニット、建物、文明、マップの名前**は、ゲーム本体の文字列ファイルから取ります。どの言語のフォルダを使うかは、言語ファイルが指定します。手で訳す必要はありません。

プレイヤー名やAIの名前のように、対戦中に記録された文字は、記録されたまま表示します。

どのページにもすべての言語ファイルが埋め込まれるので、言語はページの中で切り替わり、作り直しは要りません。選んだ言語はブラウザが覚え、一覧とレポートの間のリンクでも引き継がれます。英語が既定で、キーが足りないときの代わりにも英語を使います。

### 言語の追加

1. `src/aoe2_recap/locales/en.json`を`<コード>.json`(例: `de.json`)に写します。
2. アンダースコアで始まる2つのキーを設定します。
    - `_name`: 言語のメニューに出る名前(例: `"Deutsch"`)
    - `_game_strings`: 名前を引くゲームの言語フォルダ(例: `"de"`)。フォルダはゲームの`resources/`の中にあり、`br de en es fr hi it jp ko ms mx pl ru tr tw vi zh`です
3. ほかの値を訳します。`{n}`や`{player}`のように波括弧で囲んだ語は、ページが値を入れる場所なので、そのまま残します。
4. `aoe2-recap rebuild`を実行します。メニューに新しい言語が出ます。

ファイルの置き場所は2つあります。

- 試すとき、または自分だけで使うとき: `~/.config/aoe2-recap/locales/<コード>.json`。プログラムの変更は要りません。
- プロジェクトに加えるとき: `src/aoe2_recap/locales/<コード>.json`に置き、プルリクエストを送ります。

設定のフォルダに、同梱の言語と同じコードのファイル(`en.json`、`ja.json`)を置くと、そのファイルにあるキーだけが上書きされます。個々の文言を変えたいときに使えます。

### 言語ファイルの決まり

- `en.json`が基準です。ほかの言語でキーが足りなければ英語で表示されますが、同梱する言語はすべてのキーを持つものとします(`ja.json`と`en.json`のキーが一致することをテストが確かめます)。
- ページに新しい文言が要るときは、`en.json`と同梱のすべての言語にキーを足し、ページでは`T('キー')`で使います。表示用の文言を、Pythonのコードやレポートのデータに入れません。
- `aoe2-recap`コマンドの出力は英語だけです。

---

## Windows

Windowsは実機で検証していません。この章には、作成時に調べたこと、コードが前提にしていること、動かなかった場合に見る場所を書きます。

### 調べたこと

このツールはmacOSで開発しました。Windowsについて手元にあった材料は、Windows版のゲームのユーザフォルダだけです。

- **ゲームのユーザフォルダは、macOSと同じ構成です。** 場所は`%USERPROFILE%\Games\Age of Empires 2 DE\<Steam ID>\`で、中に`mods\local\`、`mods\mod-status.json`、`profile\`、`savegame\`があります。macOSでは、同じ構成が`~/Library/Application Support/Feral Interactive/Age Of Empires II/VFS/User/Games/Age of Empires 2 DE/`の下にあります。
- **リプレイファイルの名前も同じ形です。** `SP Replay v… @2026.04.23 225348.aoe2record`の形で、`collect`はこの名前から開始時刻を読みます。

### コードが確かめずに前提にしていること

| 前提 | 使う場面 | コードの場所 |
| :--- | :--- | :--- |
| ゲーム本体は`C:\Program Files (x86)\Steam\steamapps\common\AoE2DE`にあり、その直下に`resources\`がある(macOSでは1段深く、`AoE2DE/AgeOfEmpires2Data/resources/`) | `install`が`resources\_common\dat\`と`resources\_common\xs\Effects.xs`を読む。名前は`resources\<言語>\strings\key-value\`と`resources\_common\dat\CivTechTrees\`から引く | `paths.py`の`WINDOWS`の分岐 |
| ゲームのプロセス名は`AoE2DE_s.exe` | `uninstall`が、ゲームの起動中は実行を断る | `cli.py`の`_game_running` |
| XSスクリプトはmacOSと同じに動く | 記録 | `a2log.xs` |
| ファイルの作成時刻を`st_birthtime`で取れる(WindowsではPython 3.12以降) | `collect`が、ログの最後の書き込みより前に作られたリプレイファイルを対応づける | `cli.py`の`collect` |

設定とデータのフォルダは、どのOSでも同じ形です。Windowsでは`%USERPROFILE%\.config\aoe2-recap\`と`%USERPROFILE%\.local\share\aoe2-recap\`になります。

### 動かなかった場合

最初に`aoe2-recap paths`を実行します。このツールが使うフォルダが表示されます。検証していない環境で起きる問題の多くは、フォルダが別の場所にあることです。

| 症状 | 確かめること | 直し方 |
| :--- | :--- | :--- |
| `install`がファイルが無いと言って止まる。または`paths`の表示するゲームのフォルダが存在しない | Steamでゲームを右クリック → 管理 → ローカルファイルを閲覧。`resources`の入っているフォルダを探す | `config.toml`の`game_dir`にそのフォルダを設定する(パスの区切りは`/`で書く) |
| `game user folders not found`と出る | ユーザのフォルダ(OneDriveに移されている場合はそちら)で`Games\Age of Empires 2 DE`を探す。中にSteam IDの名前のフォルダがあり、その中に`savegame`がある | `config.toml`の`users_dir`に`Age of Empires 2 DE`フォルダを設定する |
| `install`が`Effects.xs is not what this tool expects`と言う | `<game_dir>\resources\_common\xs\Effects.xs`を開き、`EffectFunction2`の末尾に`HunnicHorseGraphic(playerId);`の行があるかを見る | ファイルの中身が違う場合は、`cli.py`の`build_effects`を合わせる必要がある。報告があると助かる |
| 対戦設定の「データ MOD:」にMODが出ない | `<ユーザフォルダ>\mods\local\A2LOG Recorder\info.json`と、その下の`resources\_common\dat\empires2_x2_p1.dat`があるか。`install`の後にゲームを起動し直したか | ゲームを終了した状態で`install`をもう一度実行する |
| チャット欄に`A2LOG: recording`が出ない | 「データ MOD:」が設定されているか。マップを名前で選んだか。1分ほど遊ぶと、`<ユーザフォルダ>\profile\`に`.xsdat`ファイルができる | ファイルができて大きくなっていれば、記録は動いていて、チャットの表示だけが出ていない |
| `.xsdat`があるのに`collect`が`No logs to collect`と言う | その`.xsdat`に`aoe2-recap dump <ファイル>`を実行する | `dump`で読めるなら、ファイルのあるフォルダと`paths`の表示を比べる |
| `collect`が`No replay file to pair with`と言う | `<ユーザフォルダ>\savegame\`に、対戦の開始時刻が名前に入った`.aoe2record`があるか | 対応づけの処理は`cli.py`の`collect`と`record_map`にある |
| `uninstall`が、ゲームを終了しているのに起動中と言う。または起動中なのに気づかない | タスクマネージャーに出るゲームのプロセス名 | `cli.py`の`_game_running`の名前を変える |
| 日本語のページで、ユニットや建物の名前が英語のままになる | `<game_dir>\resources\jp\strings\key-value\`があるか | 名前を引く処理は`names.py`にある |
| コンソールの表示が文字化けする、または表示で止まる | | 環境変数`PYTHONUTF8=1`を設定する |

コードを変えるには、リポジトリを複製して`uv run aoe2-recap …`で動かします(「ソースからの実行」を参照)。Windowsの既定値は`paths.py`と`cli.py`の数行で、それぞれに未検証である旨の注釈が付いています。

動かせた場合や、変える必要のある箇所が分かった場合は、issueかプルリクエストで知らせてもらえると助かります。特に確かめたいのは、ゲーム本体のフォルダとプロセス名の2つです。

---

## ドキュメント

| ドキュメント | 内容 |
| :--- | :--- |
| [docs_ja/BRD.md](docs_ja/BRD.md) | このツールがある理由、目的、制約 |
| [docs_ja/architecture.md](docs_ja/architecture.md) | モジュールとデータの流れ |
| [docs_ja/ADR/](docs_ja/ADR/) | 設計上の決定 |
| [docs_ja/EPICs/](docs_ja/EPICs/) | 作業項目ごとの要件と受入基準 |
| [docs_ja/notes/](docs_ja/notes/) | 調査のメモと分かったこと |
| [docs/](docs/) | 各ドキュメントの英語版 |

ドキュメントは英語で先に書き、日本語版を`docs_ja/`の同じパスに置きます。
