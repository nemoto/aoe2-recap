# Architecture: aoe2-recap

> This file is a map of the current state. It is overwritten when the structure changes.

---

## Purpose

aoe2-recap records a single-player game of Age of Empires II: Definitive Edition from inside the game and builds a post-game report from the record. This document shows which parts exist, what each is responsible for, and how data moves between them.

---

## Technology

| Category | Technology | Version | Note |
| :--- | :--- | :--- | :--- |
| Language (tool) | Python | 3.12+ | |
| Language (in game) | XS | the game's built-in scripting language | `a2log.xs` |
| Replay parser | mgz | 1.8.51 (pinned) | patched in `reader.py` |
| Report | HTML, CSS, JavaScript | no framework, no build step | one file per page |
| Package management | uv, hatchling | | installed with `uv tool install` |
| Test | pytest, pytest-mock | | |

---

## Overview

### Modules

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

| Module | Role |
| :--- | :--- |
| `a2log.xs` | Runs inside the game. Every 3 seconds writes what changed: new units and buildings, positions, hit points, targets, removals, and player values |
| `cli` | The `aoe2-recap` command: place and remove the mod, collect logs, build pages, open the list |
| `logfile` | Reads and writes the log format (a sequence of 32-bit integers) and splits a file into games |
| `reader` | Reads the header and the actions of a replay file through mgz |
| `analyze` | Turns one log and its replay file into the report data: buildings, unit tracks, battles, events, series |
| `names` | Localized names of units, buildings, civilizations and maps, from the game's own string files |
| `i18n` | Loads the language files and hands them to the pages |
| `paths` | Locations of the game, the game's user folder, the config and the data; reads the config file |
| `report.html`, `index.html`, `i18n.js` | Page templates. Data and language tables are embedded when a page is built |

### Main flows

Install:

```mermaid
sequenceDiagram
    actor Player
    Player->>cli: aoe2-recap install
    cli->>Game: read dat/ and Effects.xs
    cli->>cli: append a2log.xs to Effects.xs, add the hook that enables its rules
    cli->>Game: write mods/local/A2LOG Recorder/
```

Record, then collect and view with one command:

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

`aoe2-recap collect` runs the same steps without opening the browser. While a game is in progress neither command collects: `collect` ends there, and `view` goes straight to writing `index.html` and opening it (ADR-0006). A game is in progress when the size or last write time of the tool's logs or of the replay files in the game's folder changes during a 5-second watch. The watch is done when there is a log; on macOS, also only when the app is running.

### Data

- The log is the only source for positions, hit points, targets and removal times. The replay file supplies terrain, forests, resources, player names, civilizations, and defeats. A defeat is a resignation (an action in the replay file) or a conquest. A conquest shows as a chat line in the replay file that starts with the player mark, and it counts when the log agrees: the player records show the player alive before the line and never after it. The alive flag of the log going from 1 to 0 is a defeat by itself, but the last player's defeat ends the game and never reaches the log.
- The report data carries no display text. Names are keys (English names, or `#<number>` for objects the name table does not know), and a `names` table maps them to each language. Events are a kind plus arguments. The page turns them into text with the chosen language file.
- A page embeds every language table, so switching language needs no rebuild.
- The list page folds the games by year, month and day in the browser; the data it embeds is one entry per game. The games the player hides are kept by the browser (local storage, key `aoe2-recap-hidden`, the page names of the games), not in a file. Which groups are open is kept for the tab only (session storage), so that coming back from a report finds the list as it was.
- The report data carries `power`: per player, one value every 30 seconds of game time for army, stock, gatherers, military production, civil production and offense. The values are estimates worked out from the log when the report is built; unit costs come from `costs.json`, a table shipped with the tool (made from the data of the aoe2techtree project, MIT license). The page turns the values into shares at the time of the map, adds territory and the overall measure, and draws them as bars or pie charts. The form is kept by the browser (local storage, key `aoe2-recap-power`).

---

## Components

| Component | Responsibility | Files |
| :--- | :--- | :--- |
| Recorder script | Track objects by number, write changes, detect the start of a new game in the same app session | `src/aoe2_recap/a2log.xs` |
| Mod builder | Build `Effects.xs` for the mod and check the game's file is what is expected | `src/aoe2_recap/cli.py` (`build_effects`, `install`, `uninstall`) |
| Collector | Split, pair, copy, move away | `src/aoe2_recap/cli.py` (`game_in_progress`, `collect_and_build`, `collect`, `record_map`, `record_stamp`) |
| Log format | Record kinds and their lengths | `src/aoe2_recap/logfile.py` |
| Replay reader | Patched header parser, body reader | `src/aoe2_recap/reader.py` |
| Analysis | Building state, kill attribution, battle clustering, summary | `src/aoe2_recap/analyze.py` |
| Power | Measures of each player's power over time (army, stock, gatherers, production, offense) and the table of unit costs | `src/aoe2_recap/power.py`, `costs.json` |
| Names | String files and tech trees of the game | `src/aoe2_recap/names.py` |
| Languages | Bundled and user language files | `src/aoe2_recap/i18n.py`, `src/aoe2_recap/locales/` |
| Pages | Rendering in the browser | `src/aoe2_recap/report.html`, `index.html`, `i18n.js` |

---

## Directory layout

```
src/aoe2_recap/      the package (Python modules, a2log.xs, page templates, locales/)
tests/unit/          unit tests, one file per module
tests/commands/      tests of the command functions
docs/                documents (English)
docs_ja/             the same documents in Japanese
setup_mac.md         install guide for macOS
setup_windows.md     install guide for Windows
```

Outside the repository:

```
~/.config/aoe2-recap/config.toml        settings
~/.config/aoe2-recap/locales/           optional user language files
~/.local/share/aoe2-recap/logs/         one .xsdat and .aoe2record per game
~/.local/share/aoe2-recap/logs/raw/     original log files moved out of the game folder
~/.local/share/aoe2-recap/reports/      report pages, summaries, index.html
<game user folder>/mods/local/A2LOG Recorder/   the mod
```

---

## Environment variables

| Name | Content | Where it is set |
| :--- | :--- | :--- |
| `XDG_CONFIG_HOME` | Base of the config folder (optional) | the user's shell |
| `XDG_DATA_HOME` | Base of the data folder (optional) | the user's shell |

There are no secrets.

---

## Design policies and constraints

| Kind | Content |
| :--- | :--- |
| Constraint | Only XS scripts and local mods are used to get data out of the game (ADR-0001) |
| Constraint | The log format is append-only in meaning: existing record kinds keep their number and length (ADR-0002) |
| Constraint | mgz is pinned to 1.8.51 and patched in `reader.py` only (ADR-0003) |
| Constraint | Report data carries no display text; pages are single files with everything embedded (ADR-0004) |
| Constraint | Logs are never deleted; in the game's folders the tool touches only what it owns (ADR-0005) |
| Policy | Command output is English only. Language files are for the report pages |

---

## Related documents

| Document | Content |
| :--- | :--- |
| `docs/BRD.md` | Business requirements and the list of work items |
| `docs/ADR/` | Design decisions |
| `docs/EPICs/` | Requirements and acceptance criteria per work item |
| `docs/notes/` | Notes and findings from the investigation |
| `README.md` | Guide for users |
| `README_dev.md` | How it works, running from source, adding a language |
