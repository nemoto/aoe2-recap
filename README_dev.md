# aoe2-recap for developers

日本語: [README_dev_ja.md](README_dev_ja.md)

How the tool works, how to run it from source, how to add a language, and what to check on Windows. For how to use it, see [README.md](README.md).

---

## How it works

1. **The recorder mod.** `aoe2-recap install` builds a local data mod, "A2LOG Recorder", from the game's own files: a copy of the game's `dat/` folder, and the game's `Effects.xs` with the recording script `a2log.xs` appended. The game loads `Effects.xs` of the selected data mod for every game, on any standard map.
2. **Recording.** Every 3 seconds the script writes what changed since the last time: new units and buildings, positions, hit points, targets, removals, and player values. The output is a sequence of 32-bit integers in `profile/<map>.xsdat` in the game's user folder.
3. **Collecting.** `aoe2-recap view` (or `collect`) splits that file into games, pairs each game with the replay file the game saved (`.aoe2record`), and copies both to the data folder. The replay file supplies what the script does not record: terrain, forests, resources, player names and civilizations.
4. **Analysis.** From one log and its replay file the tool computes building states, unit tracks, battles, events and per-minute series.
5. **Pages.** The result is embedded as JSON into one HTML file per game. A second page lists all games. The pages have no server and load nothing from the network.

```
game ── a2log.xs ──> profile/*.xsdat ─┐
game ──────────────> savegame/*.aoe2record ─┤ collect ──> logs/ ── analyze ──> reports/*.html
```

More detail: [docs/architecture.md](docs/architecture.md). The reasons behind the main choices: [docs/ADR/](docs/ADR/).

## Running from source

```
git clone https://github.com/nemoto/aoe2-recap.git
cd aoe2-recap
uv run pytest
uv run aoe2-recap view
```

`uv run aoe2-recap …` uses the code in the working tree. After changing `a2log.xs`, quit the game and run `uv run aoe2-recap install`. After changing the analysis or the page templates, run `uv run aoe2-recap rebuild`.

`aoe2-recap dump FILE` prints an outline of a log file.

| Path | Content |
| :--- | :--- |
| `src/aoe2_recap/a2log.xs` | The script that runs in the game |
| `src/aoe2_recap/cli.py` | Commands: install, collect, build pages |
| `src/aoe2_recap/logfile.py` | The log format |
| `src/aoe2_recap/reader.py` | Reading replay files |
| `src/aoe2_recap/analyze.py` | Report data from a log and a replay file |
| `src/aoe2_recap/power.py`, `costs.json` | Measures of power for the report, and the unit costs they use (made from the data of the aoe2techtree project, MIT license) |
| `src/aoe2_recap/names.py` | Names of units, buildings, civilizations and maps from the game's string files |
| `src/aoe2_recap/i18n.py`, `locales/` | Language files |
| `src/aoe2_recap/report.html`, `index.html`, `i18n.js` | Page templates |
| `tests/` | Tests. A test names the acceptance criteria it covers in its docstring |

---

## Languages

Two kinds of text appear in a page, and they come from different places.

- **Text of the page itself** (headings, labels, messages) comes from a language file, `src/aoe2_recap/locales/<code>.json`.
- **Names of units, buildings, civilizations and maps** come from the game's own string files, in the language folder the language file names. Nothing has to be translated by hand.

Text recorded during the game, such as player names and AI names, is shown as recorded.

Every page embeds all language files, so the language is switched in the page without rebuilding. The choice is kept by the browser and passed along the links between the list and the reports. English is the default and the fallback for missing keys.

### Adding a language

1. Copy `src/aoe2_recap/locales/en.json` to `<code>.json` (for example `de.json`).
2. Set the two keys that start with an underscore:
    - `_name`: the label in the language menu, for example `"Deutsch"`
    - `_game_strings`: the game's language folder for names, for example `"de"`. The folders are in the game's `resources/` folder: `br de en es fr hi it jp ko ms mx pl ru tr tw vi zh`
3. Translate the other values. Words in braces such as `{n}` or `{player}` are filled in by the page and must stay as they are.
4. Run `aoe2-recap rebuild`. The new language appears in the menu.

Where to put the file:

- To try a language, or to keep it for yourself: `~/.config/aoe2-recap/locales/<code>.json`. No change to the program is needed.
- To add it to the project: `src/aoe2_recap/locales/<code>.json`, and send a pull request.

A file in the config folder with the code of a bundled language (`en.json`, `ja.json`) overrides only the keys it contains. That is a way to change single texts.

### Rules for language files

- `en.json` is the reference. A key missing in another language falls back to English, but bundled languages are expected to have every key (a test checks `ja.json` against `en.json`).
- When a page needs a new text, add a key to `en.json` and to every bundled language, and use it with `T('key')` in the page. No display text goes into Python code or into the report data.
- Command output of `aoe2-recap` is English only.

---

## Windows

Windows has not been verified on a real machine. This chapter records what was checked when the tool was written, what the code assumes, and where to look when something does not work.

### What was checked

The tool was developed on macOS. The only Windows material available was the user folder of a Windows installation of the game.

- **The game's user folder has the same layout as on macOS.** It is `%USERPROFILE%\Games\Age of Empires 2 DE\<Steam ID>\`, and contains `mods\local\`, `mods\mod-status.json`, `profile\` and `savegame\`. On macOS the same tree sits under `~/Library/Application Support/Feral Interactive/Age Of Empires II/VFS/User/Games/Age of Empires 2 DE/`.
- **Replay files have the same names**: `SP Replay v… @2026.04.23 225348.aoe2record`. `collect` reads the start time from this name.

### What the code assumes without having checked

| Assumption | Where it is used | In the code |
| :--- | :--- | :--- |
| The game is in `C:\Program Files (x86)\Steam\steamapps\common\AoE2DE`, and `resources\` is directly inside it. (On macOS there is one more level: `AoE2DE/AgeOfEmpires2Data/resources/`.) | `install` reads `resources\_common\dat\` and `resources\_common\xs\Effects.xs`. Names come from `resources\<language>\strings\key-value\` and `resources\_common\dat\CivTechTrees\` | `paths.py`, the `WINDOWS` branch |
| The game's process is `AoE2DE_s.exe` | `uninstall` refuses to run while the game is running | `cli.py`, `_game_running` |
| The XS script behaves the same as on macOS | Recording | `a2log.xs` |
| A file's creation time is available as `st_birthtime` (Python 3.12 and later on Windows) | `collect` pairs a log with the replay files created before the log's last write | `cli.py`, `collect` |

The config and data folders are the same on every OS: `%USERPROFILE%\.config\aoe2-recap\` and `%USERPROFILE%\.local\share\aoe2-recap\`.

### When something does not work

Start with `aoe2-recap paths`. It prints the folders the tool uses. Most problems on an untested system are a folder that is somewhere else.

| Symptom | What to check | Fix |
| :--- | :--- | :--- |
| `install` fails with a missing file, or `paths` shows a game folder that does not exist | In Steam: right-click the game → Manage → Browse local files. Find the folder that contains `resources` | Set `game_dir` in `config.toml` to that folder (use `/` in the path) |
| `game user folders not found` | Look for `Games\Age of Empires 2 DE` in your user folder, or in a OneDrive-redirected one. It contains a folder named by your Steam ID, with `savegame` inside | Set `users_dir` in `config.toml` to the `Age of Empires 2 DE` folder |
| `install` says `Effects.xs is not what this tool expects` | Open `<game_dir>\resources\_common\xs\Effects.xs` and look for the line `HunnicHorseGraphic(playerId);` at the end of `EffectFunction2` | If the file differs, `build_effects` in `cli.py` has to be adapted. Please report it |
| The mod is not offered as Data Mod | `<user folder>\mods\local\A2LOG Recorder\info.json` and `resources\_common\dat\empires2_x2_p1.dat` under it exist. Restart the game after `install` | Run `install` again with the game closed |
| The chat never shows `A2LOG: recording` | Data Mod is set, and the map was chosen by name. After a minute of play, a `.xsdat` file should be in `<user folder>\profile\` | If the file is there and grows, recording works and only the chat line is missing |
| `collect` says `No logs to collect` although a `.xsdat` exists | `aoe2-recap dump <file>` on the `.xsdat` | If `dump` reads it, compare the folder with what `paths` prints |
| `collect` says `No replay file to pair with` | `<user folder>\savegame\` has a `.aoe2record` with the start time of the game in its name | The pairing is in `collect` and `record_map` in `cli.py` |
| `uninstall` says the game is running when it is not, or does not notice that it is | The name of the game's process in Task Manager | Change the name in `_game_running` in `cli.py` |
| Unit and building names stay in English in a Japanese page | `<game_dir>\resources\jp\strings\key-value\` exists | The lookup is in `names.py` |
| Garbled or failing output in the console | | Set the environment variable `PYTHONUTF8=1` |

To change the code, clone the repository and run it with `uv run aoe2-recap …` (see "Running from source"). The Windows defaults are a few lines in `paths.py` and `cli.py`, each marked with a comment that says they are not verified.

If you get it working, or find what has to change, an issue or a pull request with what you found is welcome. The two things most worth confirming are the game folder and the process name.

---

## Documents

| Document | Content |
| :--- | :--- |
| [docs/BRD.md](docs/BRD.md) | Why the tool exists, goals, constraints |
| [docs/architecture.md](docs/architecture.md) | Modules and data flow |
| [docs/ADR/](docs/ADR/) | Design decisions |
| [docs/EPICs/](docs/EPICs/) | Requirements and acceptance criteria per work item |
| [docs/notes/](docs/notes/) | Notes and findings from the investigation |
| [docs_ja/](docs_ja/) | Japanese versions of all documents |

Documents are written in English first; the Japanese version is under the same path in `docs_ja/`.
