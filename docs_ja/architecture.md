# アーキテクチャ:aoe2-recap

> このファイルは現状を示す地図である。構造が変わったときに上書きする。

---

## 目的

aoe2-recapは、Age of Empires II: Definitive Editionのシングルプレイヤーの対戦をゲームの中から記録し、その記録から対戦後レポートを作る。この文書は、どの部品があり、それぞれが何に責任を持ち、部品のあいだをデータがどう流れるかを示す。

---

## 技術スタック

| 分類 | 技術 | バージョン | 備考 |
| :--- | :--- | :--- | :--- |
| 言語(ツール) | Python | 3.12+ | |
| 言語(ゲーム内) | XS | ゲームに組み込まれたスクリプト言語 | `a2log.xs` |
| リプレイのパーサー | mgz | 1.8.51(固定) | `reader.py`でパッチを当てる |
| レポート | HTML、CSS、JavaScript | フレームワークなし、ビルド工程なし | 1ページにつき1ファイル |
| パッケージ管理 | uv、hatchling | | `uv tool install`でインストールする |
| テスト | pytest、pytest-mock | | |

---

## アーキテクチャ概要

### モジュール構成

```mermaid
flowchart LR
    subgraph Game
        mod["A2LOG Recorder (data mod)<br>Effects.xs + a2log.xs"]
        xsdat[("profile/*.xsdat")]
        rec[("savegame/*.aoe2record")]
        strings[("string files, tech trees")]
    end
    subgraph aoe2-recap
        cli
        logfile
        reader
        analyze
        names
        i18n
        paths
        pages["report.html / index.html / i18n.js"]
        locales[("locales/*.json")]
    end
    cli -- install --> mod
    mod -- writes during a game --> xsdat
    cli -- collect --> logfile
    logfile --> xsdat
    cli --> rec
    cli -- build --> analyze
    analyze --> logfile
    analyze --> reader
    reader --> rec
    analyze --> names
    names --> strings
    analyze --> i18n
    i18n --> locales
    cli --> pages
    cli --> i18n
    cli --> paths
    names --> paths
    i18n --> paths
```

| モジュール | 役割 |
| :--- | :--- |
| `a2log.xs` | ゲームの中で動く。3秒ごとに、変化したものを書き込む。対象は、新しいユニットと建物、位置、体力、ターゲット、消滅、プレイヤーの値である |
| `cli` | `aoe2-recap`コマンド。MODの配置と削除、ログの取り込み、ページの生成、一覧を開く操作を受け持つ |
| `logfile` | ログの形式(32ビット整数の列)を読み書きし、1つのファイルを対戦ごとに分割する |
| `reader` | mgzを通して、リプレイファイルのヘッダーとアクションを読む |
| `analyze` | 1つのログとそのリプレイファイルを、レポートのデータに変換する。データは、建物、ユニットの軌跡、戦闘、イベント、時系列からなる |
| `names` | ユニット、建物、文明、マップの各言語での名前を、ゲーム自身の文字列ファイルから取り出す |
| `i18n` | 言語ファイルを読み込み、ページに渡す |
| `paths` | ゲーム、ゲームのユーザーフォルダ、設定、データの場所を持つ。設定ファイルを読む |
| `report.html`、`index.html`、`i18n.js` | ページのテンプレート。ページを生成するときに、データと言語テーブルを埋め込む |

### 主要フロー

インストール:

```mermaid
sequenceDiagram
    actor Player
    Player->>cli: aoe2-recap install
    cli->>Game: read dat/ and Effects.xs
    cli->>cli: append a2log.xs to Effects.xs, add the hook that enables its rules
    cli->>Game: write mods/local/A2LOG Recorder/
```

記録の後、1つのコマンドで取り込みと閲覧を行う:

```mermaid
sequenceDiagram
    actor Player
    Player->>Game: play with Data Mod = A2LOG Recorder
    Game->>Game: a2log.xs appends to profile/<map>.xsdat every 3 seconds
    Player->>cli: aoe2-recap view
    cli->>cli: watch the logs for 5 seconds, stop here if a game is in progress
    cli->>logfile: split the .xsdat into games
    cli->>cli: pair each game with its replay file (same map, start time)
    cli->>cli: copy both to logs/, move the original to logs/raw/
    cli->>analyze: build the report data
    analyze->>reader: map, players, defeats from the replay file
    analyze->>names: names for every language file
    cli->>cli: write reports/<game>.html, <game>.json, index.html
    cli->>Player: open reports/index.html in the browser
```

`aoe2-recap collect`は、同じ手順をブラウザを開かずに行う。対戦が進行中の間は、どちらのコマンドも取り込まない。`collect`はそこで終わり、`view`は`index.html`の書き出しと表示だけを行う(ADR-0006)。ゲームのフォルダにあるこのツールのログかリプレイファイルの大きさか更新時刻が、5秒間見ている間に変化したら、対戦が進行中とする。見るのは、ログがある時である。macOSでは、さらにアプリが起動中の時だけ見る。

### データ

- 位置、体力、ターゲット、消滅時刻の情報源はログだけである。リプレイファイルは、地形、森、資源、プレイヤー名、文明、敗北を提供する。敗北は、降参(リプレイファイルの中のアクション)か、滅亡である。滅亡は、リプレイファイルの中の、プレイヤーの記号で始まるチャットの行に現れる。この行は、ログと食い違わない時に敗北として数える。食い違わないとは、ログのプレイヤー記録が、その行より前にそのプレイヤーの生存を示し、その行より後には示さないことである。ログの生存フラグが1から0に変わることは、それだけで敗北である。ただし、最後のプレイヤーの敗北は対戦を終わらせるので、ログには届かない。
- レポートのデータは表示用の文字列を持たない。名前はキー(英語名、または名前テーブルに無いオブジェクトでは`#<番号>`)であり、`names`テーブルがキーを各言語の名前に対応づける。イベントは種類と引数の組である。ページが、選ばれた言語ファイルを使ってそれらを文字列に変える。
- ページはすべての言語テーブルを埋め込んでいるので、言語の切り替えに再生成は要らない。
- 一覧のページは、ブラウザの中で対戦を年、月、日に折りたたむ。埋め込むデータは1つの対戦につき1項目である。プレイヤーが隠した対戦は、ファイルではなくブラウザが覚える(ローカルストレージ、キーは`aoe2-recap-hidden`、値は対戦のページ名)。開いているまとまりは、そのタブの間だけ覚える(セッションストレージ)。レポートから戻った時に、一覧が前の状態で出るようにするためである。
- レポートのデータは`power`を持つ。プレイヤーごとに、対戦の時間の30秒ごとの値で、軍隊力、資源の手持ち、採集している数、軍事生産力、民事生産力、攻勢がある。値は、レポートを作る時にログから求めた見積もりである。ユニットのコストは、ツールに同梱する表`costs.json`(aoe2techtreeプロジェクトのデータから作成、MITライセンス)から取る。ページは、マップの時刻での値を取り分に直し、領土力と総合力を加えて、棒か円グラフで描く。選んだ形はブラウザが覚える(ローカルストレージ、キー`aoe2-recap-power`)。

---

## 主要コンポーネントと責務

| コンポーネント | 責務 | ファイル |
| :--- | :--- | :--- |
| 記録スクリプト | オブジェクトを番号で追跡し、変化を書き込み、同じアプリの起動中に新しい対戦が始まったことを検出する | `src/aoe2_recap/a2log.xs` |
| MODの生成 | MOD用の`Effects.xs`を組み立て、ゲームのファイルが想定どおりかを確認する | `src/aoe2_recap/cli.py`(`build_effects`、`install`、`uninstall`) |
| 取り込み | 分割、対応づけ、コピー、退避 | `src/aoe2_recap/cli.py`(`game_in_progress`、`collect_and_build`、`collect`、`record_map`、`record_stamp`) |
| ログの形式 | レコードの種類とその長さ | `src/aoe2_recap/logfile.py` |
| リプレイの読み取り | パッチを当てたヘッダーのパーサー、本体の読み取り | `src/aoe2_recap/reader.py` |
| 分析 | 建物の状態、撃破の帰属、戦闘のクラスタリング、サマリー | `src/aoe2_recap/analyze.py` |
| 勢力 | 各プレイヤーの勢力の指標の時間変化(軍隊力、資源の手持ち、採集している数、生産力、攻勢)と、ユニットのコストの表 | `src/aoe2_recap/power.py`、`costs.json` |
| 名前 | ゲームの文字列ファイルとテクノロジーツリー | `src/aoe2_recap/names.py` |
| 言語 | 同梱の言語ファイルとユーザーの言語ファイル | `src/aoe2_recap/i18n.py`、`src/aoe2_recap/locales/` |
| ページ | ブラウザでの描画 | `src/aoe2_recap/report.html`、`index.html`、`i18n.js` |

---

## ディレクトリ構成

```
src/aoe2_recap/      パッケージ(Pythonモジュール、a2log.xs、ページのテンプレート、locales/)
tests/unit/          単体テスト。モジュールごとに1ファイル
tests/commands/      コマンドの関数のテスト
docs/                ドキュメント(英語)
docs_ja/             同じドキュメントの日本語版
setup_mac.md         macOS用のインストール手順書
setup_windows.md     Windows用のインストール手順書
```

リポジトリの外:

```
~/.config/aoe2-recap/config.toml        設定
~/.config/aoe2-recap/locales/           ユーザーが任意で置く言語ファイル
~/.local/share/aoe2-recap/logs/         対戦ごとに.xsdatと.aoe2recordが1つずつ
~/.local/share/aoe2-recap/logs/raw/     ゲームのフォルダから移した元のログファイル
~/.local/share/aoe2-recap/reports/      レポートのページ、サマリー、index.html
<game user folder>/mods/local/A2LOG Recorder/   MOD
```

---

## 環境変数

| 名前 | 内容 | 設定する場所 |
| :--- | :--- | :--- |
| `XDG_CONFIG_HOME` | 設定フォルダの基点(任意) | ユーザーのシェル |
| `XDG_DATA_HOME` | データフォルダの基点(任意) | ユーザーのシェル |

秘密情報は無い。

---

## 主要な設計方針・制約

| 種別 | 内容 |
| :--- | :--- |
| 制約 | ゲームからデータを取り出す手段は、XSスクリプトとローカルMODだけとする(ADR-0001) |
| 制約 | ログの形式は、意味の上で追加だけを許す。既存のレコードの種類は番号と長さを変えない(ADR-0002) |
| 制約 | mgzは1.8.51に固定し、パッチは`reader.py`の中だけで当てる(ADR-0003) |
| 制約 | レポートのデータは表示用の文字列を持たない。ページはすべてを埋め込んだ単一のファイルである(ADR-0004) |
| 制約 | ログは決して削除しない。ゲームのフォルダの中では、このツールは自分が所有するものだけに触れる(ADR-0005) |
| 方針 | コマンドの出力は英語だけとする。言語ファイルはレポートのページのためのものである |

---

## 関連ドキュメント

| ドキュメント | 内容 |
| :--- | :--- |
| `docs_ja/BRD.md` | ビジネス要求と作業項目の一覧 |
| `docs_ja/ADR/` | 設計上の決定 |
| `docs_ja/EPICs/` | 作業項目ごとの要件と受入基準 |
| `docs_ja/notes/` | 調査で得たメモと知見 |
| `README_ja.md` | 利用者向けの案内 |
| `README_dev_ja.md` | 動作の仕組み、ソースからの実行、言語の追加 |
