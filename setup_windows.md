# Setup on Windows

日本語: [docs_ja/setup_windows.md](docs_ja/setup_windows.md)

> Windows has not been tested on a real machine yet. The folder layout of the game's user folder was checked against a Windows installation, but the commands below were not run there. If something does not work, see [Windows in README_dev.md](README_dev.md#windows) for what to check.

aoe2-recap needs Python 3.12 or later and uv, a tool that installs Python programs. The steps below use winget, which is part of Windows 10 and 11. If you already manage Python and uv your own way, skip to step 2.

## 1. Install uv

Open PowerShell and run:

```
winget install --id=astral-sh.uv -e
```

Close PowerShell and open it again. uv downloads a suitable Python by itself, so Python does not have to be installed separately.

## 2. Install aoe2-recap

```
uv tool install git+https://github.com/nemoto/aoe2-recap.git
```

This step needs Git. If it is missing, install it with `winget install --id Git.Git -e` and open PowerShell again.

If PowerShell then says that `aoe2-recap` is not found, run `uv tool update-shell` and open a new PowerShell window.

## 3. Place the recorder mod

Quit the game if it is running, then:

```
aoe2-recap install
```

This places the mod "A2LOG Recorder" in the game's local mods folder. Run it again after every game update.

If the command says the game folders were not found, see "When the game is in another place" below.

## 4. Play

Go on with "How to play" in [README.md](README.md).

## Updating and removing

```
uv tool upgrade aoe2-recap      # update the command
aoe2-recap install              # then place the mod again
```

```
aoe2-recap uninstall            # remove the mod (quit the game first)
uv tool uninstall aoe2-recap    # remove the command
```

Logs and reports stay in `%USERPROFILE%\.local\share\aoe2-recap\` and the config in `%USERPROFILE%\.config\aoe2-recap\`. Delete these folders by hand if you no longer need them.

## When the game is in another place

`aoe2-recap paths` prints the folders the tool uses. The defaults are:

- Game: `C:\Program Files (x86)\Steam\steamapps\common\AoE2DE`
- User folders: `%USERPROFILE%\Games\Age of Empires 2 DE`

Many people keep their Steam library on another drive. In that case set `game_dir` in `%USERPROFILE%\.config\aoe2-recap\config.toml` to the game's folder that contains `resources`, for example:

```
game_dir = "D:/SteamLibrary/steamapps/common/AoE2DE"
```
