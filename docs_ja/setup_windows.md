# Windowsでのセットアップ

English: [../setup_windows.md](../setup_windows.md)

> Windowsは実機でまだテストしていません。ゲームのユーザーフォルダの構成はWindowsのインストール環境と照らして確認しましたが、以下のコマンドはWindows上で実行していません。動かないところがあれば、[README_dev_ja.mdの「Windows」](../README_dev_ja.md#windows)に、確かめる点を書いてあります。

aoe2-recapには、Python 3.12以上と、Pythonのプログラムをインストールするツールであるuvが必要です。以下の手順では、Windows 10と11に含まれているwingetを使います。Pythonとuvをすでに別の方法で管理している場合は、手順2に進みます。

## 1. uvをインストールする

PowerShellを開き、次のコマンドを実行します。

```
winget install --id=astral-sh.uv -e
```

PowerShellを閉じて、開き直します。uvは適切なPythonを自分でダウンロードするので、Pythonを別にインストールする必要はありません。

## 2. aoe2-recapをインストールする

```
uv tool install git+https://github.com/nemoto/aoe2-recap.git
```

この手順にはGitが必要です。Gitが無い場合は、`winget install --id Git.Git -e`でインストールし、PowerShellを開き直します。

このあとPowerShellに`aoe2-recap`が見つからないと表示された場合は、`uv tool update-shell`を実行し、PowerShellの新しいウィンドウを開きます。

## 3. 記録用MODを配置する

ゲームが起動していれば終了し、次のコマンドを実行します。

```
aoe2-recap install
```

このコマンドは、MOD「A2LOG Recorder」をゲームのローカルMODフォルダに配置します。ゲームが更新されるたびにもう一度実行します。

ゲームのフォルダが見つからないとコマンドが表示した場合は、下の「ゲームが別の場所にある場合」を参照します。

## 4. 遊ぶ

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

ログとレポートは`%USERPROFILE%\.local\share\aoe2-recap\`に、設定は`%USERPROFILE%\.config\aoe2-recap\`に残ります。不要になったら、これらのフォルダを手で削除します。

## ゲームが別の場所にある場合

`aoe2-recap paths`は、このツールが使うフォルダを表示します。既定の場所は次の2つです。

- ゲーム:`C:\Program Files (x86)\Steam\steamapps\common\AoE2DE`
- ユーザーフォルダ:`%USERPROFILE%\Games\Age of Empires 2 DE`

Steamライブラリを別のドライブに置いている人は多くいます。その場合は、`%USERPROFILE%\.config\aoe2-recap\config.toml`の`game_dir`に、`resources`が入っているゲームのフォルダを設定します。例:

```
game_dir = "D:/SteamLibrary/steamapps/common/AoE2DE"
```
