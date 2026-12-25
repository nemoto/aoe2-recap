# macOSでのセットアップ

English: [../setup_mac.md](../setup_mac.md)

aoe2-recapには、Python 3.12以上と、Pythonのプログラムをインストールするツールであるuvが必要です。以下の手順ではHomebrewを使います。Pythonとuvをすでに別の方法で管理している場合は、手順3に進みます。

## 1. Homebrewをインストールする

`brew`コマンドがまだ使えない場合は、ターミナルを開き、https://brew.sh/ の案内に従います。

## 2. uvをインストールする

```
brew install uv
```

uvは適切なPythonを自分でダウンロードするので、Pythonを別にインストールする必要はありません。

## 3. aoe2-recapをインストールする

```
uv tool install git+https://github.com/nemoto/aoe2-recap.git
```

このあとターミナルに`aoe2-recap`が見つからないと表示された場合は、`uv tool update-shell`を実行し、ターミナルの新しいウィンドウを開きます。

## 4. 記録用MODを配置する

ゲームが起動していれば終了し、次のコマンドを実行します。

```
aoe2-recap install
```

このコマンドは、MOD「A2LOG Recorder」をゲームのローカルMODフォルダに配置します。ゲームが更新されるたびにもう一度実行します。

ゲームのフォルダが見つからないとコマンドが表示した場合は、下の「ゲームが別の場所にある場合」を参照します。

## 5. 遊ぶ

[README_ja.md](../README_ja.md)の「遊び方」に進みます。

## 更新と削除

```
uv tool upgrade aoe2-recap      # コマンドを更新します
aoe2-recap install              # そのあとMODを配置し直します
```

```
aoe2-recap uninstall            # MODを取り除きます(先にゲームを終了します)
uv tool uninstall aoe2-recap    # コマンドを取り除きます
```

ログとレポートは`~/.local/share/aoe2-recap/`に、設定は`~/.config/aoe2-recap/`に残ります。不要になったら、これらのフォルダを手で削除します。

## ゲームが別の場所にある場合

`aoe2-recap paths`は、このツールが使うフォルダを表示します。既定の場所は次の2つです。

- ゲーム:`~/Library/Application Support/Steam/steamapps/common/AoE2DE/AgeOfEmpires2Data`
- ユーザーフォルダ:`~/Library/Application Support/Feral Interactive/Age Of Empires II/VFS/User/Games/Age of Empires 2 DE`

Steamライブラリが別の場所にある場合は、`~/.config/aoe2-recap/config.toml`で`game_dir`(必要なら`users_dir`も)を設定します。
