# Setup on macOS

日本語: [docs_ja/setup_mac.md](docs_ja/setup_mac.md)

aoe2-recap needs Python 3.12 or later and uv, a tool that installs Python programs. The steps below use Homebrew. If you already manage Python and uv your own way, skip to step 3.

## 1. Install Homebrew

If the `brew` command is not available yet, open Terminal and follow the instruction at https://brew.sh/.

## 2. Install uv

```
brew install uv
```

uv downloads a suitable Python by itself, so Python does not have to be installed separately.

## 3. Install aoe2-recap

```
uv tool install git+https://github.com/nemoto/aoe2-recap.git
```

If the terminal then says that `aoe2-recap` is not found, run `uv tool update-shell` and open a new Terminal window.

## 4. Place the recorder mod

Quit the game if it is running, then:

```
aoe2-recap install
```

This places the mod "A2LOG Recorder" in the game's local mods folder. Run it again after every game update.

If the command says the game folders were not found, see "When the game is in another place" below.

## 5. Play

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

Logs and reports stay in `~/.local/share/aoe2-recap/` and the config in `~/.config/aoe2-recap/`. Delete these folders by hand if you no longer need them.

## When the game is in another place

`aoe2-recap paths` prints the folders the tool uses. The defaults are:

- Game: `~/Library/Application Support/Steam/steamapps/common/AoE2DE/AgeOfEmpires2Data`
- User folders: `~/Library/Application Support/Feral Interactive/Age Of Empires II/VFS/User/Games/Age of Empires 2 DE`

If your Steam library is somewhere else, set `game_dir` (and `users_dir` if needed) in `~/.config/aoe2-recap/config.toml`.
