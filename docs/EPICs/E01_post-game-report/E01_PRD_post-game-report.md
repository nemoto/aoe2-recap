---
doc_mode: lite
---

# Work item requirements (PRD)
**Work item:** E01 Post-game report (first release)

---

## 1. Document information
| Item | Content |
| :--- | :--- |
| Related BRD | `docs/BRD.md` (BR-3, BR-4, BR-5) |

---

## 2. Problem and purpose

### 2.1 Problem
A player who has finished a single-player skirmish cannot see where and when units fought, which army was lost where, or how territory moved, without watching the replay again. The replay file does not contain unit positions or deaths, so no tool outside the game can show this from the replay alone.

### 2.2 Goal and success indicators

| Indicator | Target | How it is measured |
| :--- | :--- | :--- |
| Length of game recorded to the end | 75 minutes with 3 players | Duration printed by `collect` against the game's clock |
| Steps from the end of a game to the report | 2 commands | `collect`, `view` |
| Report size for that game | 2 MB or less, one file | Size of the HTML file |

### 2.3 Target users
Players of single-player skirmish on the Steam version of the game, on macOS or Windows, who can run commands in a terminal.

---

## 3. Scope

### 3.1 In scope
- Recording units, buildings and player values during a single-player game on a standard map chosen by name
- Placing and removing the recorder mod
- Collecting logs per game and pairing them with replay files
- A report page per game and a list of games
- English and Japanese pages, switchable in the page; further languages by adding a file

### 3.2 Out of scope
- Multiplayer games
- Games whose map was picked with "Random"
- Scenarios and campaigns
- Recording without a data mod (keeping achievements)
- Verification on a real Windows machine (the code supports Windows; it is to be verified later)

---

## 4. User stories

| ID | User story | Priority |
| :--- | :--- | :--- |
| US-1 | As a player, I want to turn recording on with one setting in the game setup, so that I can record a game on any standard map. | P0 |
| US-2 | As a player, I want one command to take the logs out of the game and file them per game, so that I do not handle files by hand. | P0 |
| US-3 | As a player, I want a report that shows what happened on the map over time, so that I can review the game without watching the replay. | P0 |
| US-4 | As a player, I want a list of my recorded games that opens in the browser, so that I can find a report. | P0 |
| US-5 | As a player, I want to read the pages in my language, so that I do not have to translate unit names in my head. | P1 |
| US-6 | As a player, I want to remove the recorder cleanly, so that the game is as it was before. | P1 |

---

## 5. Details and acceptance criteria

### US-1: Recording with the data mod
* **Overview:** `install` builds the mod "A2LOG Recorder" from the game's own files. With the mod selected as Data Mod, the script writes the log during the game and tells the player in the chat whether it is recording.
* **Acceptance criteria:**

| ID | Criterion | Judged by |
| :--- | :--- | :--- |
| AC-1-1 | The `Effects.xs` built for the mod contains the game's `Effects.xs`, the recording script, and calls that enable the two recording rules inside `EffectFunction2`. | machine |
| AC-1-2 | When the game's `Effects.xs` does not contain the expected hook line, building stops with an error and nothing is written. | machine |
| AC-1-3 | `install` writes the mod folder with `info.json`, the copied `dat/` folder and `Effects.xs`, and a record of the game files it was built from; `check_mod` reports when those game files have changed since. | machine |
| AC-1-4 | In a game with the mod selected and a map chosen by name, the chat shows `A2LOG: recording` within the first minute and a `.xsdat` file appears in the profile folder. | human |
| AC-1-5 | In a game whose map was picked with "Random", the chat shows `A2LOG: NOT recording (map picked by Random)` and the game plays normally. | human |

### US-2: Collecting logs
* **Overview:** `collect` splits each log file into games, pairs each game with its replay file, copies both into `logs/` under a name that starts with the game's start time, and moves the original file to `logs/raw/`.
* **Acceptance criteria:**

| ID | Criterion | Judged by |
| :--- | :--- | :--- |
| AC-2-1 | A log file that contains several games is split at each header record into one integer sequence per game; a truncated tail is dropped. | machine |
| AC-2-2 | Reading a log yields its records in order and stops at the last complete record when the data is cut off. A record of a kind that is no longer written is skipped by its length. | machine |
| AC-2-3 | Each game is paired with the replay file of the same map that started before the log's last write; with several games and several replay files they are paired from the newest. The pair is stored as `<start time>_<map>.xsdat` and `.aoe2record`. | machine |
| AC-2-4 | A game with no matching replay file is stored as `unpaired-…` and is not turned into a report. | machine |
| AC-2-5 | After collecting, the original log file is in `logs/raw/` and no longer in the profile folder. Running `collect` again on a file that contains an already collected game does not store that game twice. | machine |
| AC-2-6 | A `.xsdat` file that does not start with this tool's header record is left untouched. | machine |

### US-3: The report
* **Overview:** The report data is built from one log and its replay file: buildings with completion and damage, unit tracks, battles, events, per-minute series, and a breakdown of what was made and lost.
* **Acceptance criteria:**

| ID | Criterion | Judged by |
| :--- | :--- | :--- |
| AC-3-1 | Attacks close in place and time form one battle regardless of the direction of attack; attacks separated by more than the time gap form separate battles; a group with fewer attacks than the minimum is not a battle. | machine |
| AC-3-2 | A building counts as completed when its hit points first reach the full value of its kind; a foundation that disappears at 1 hit point is never completed; a later drop below full is reported as a damaged span. | machine |
| AC-3-3 | A unit that stood still and then moved gets an extra point at its old position just before the move, so that the page does not draw a slow drift. | machine |
| AC-3-4 | Reading a log returns, per object, its owner, type, positions, hit points, targets and removal time, and per player the recorded values with their time. | machine |
| AC-3-5 | The report page shows the map with a time slider, layers that can be switched, battles, events, charts and the breakdown tables, and clicking a battle moves the map and the time to it. | human |

### US-4: The list of games
* **Overview:** Each report has a summary file. The list page is built from the summaries, newest first.
* **Acceptance criteria:**

| ID | Criterion | Judged by |
| :--- | :--- | :--- |
| AC-4-1 | A built page is one HTML file that contains its data and all language tables, and refers to no external script, style sheet or image. | machine |
| AC-4-2 | The list contains the games whose duration is at least the configured minimum, newest first, and leaves out summaries written in an older format. | machine |
| AC-4-3 | `view` opens the list in the default browser; with `--no-open` it only prints the path. | machine |

### US-5: Languages
* **Overview:** Page text comes from language files. English is the default and the fallback.
* **Acceptance criteria:**

| ID | Criterion | Judged by |
| :--- | :--- | :--- |
| AC-5-1 | The bundled English and Japanese language files have the same set of keys, and each names its label and the game's string folder. | machine |
| AC-5-2 | The default language is English; the config key `lang` changes it; a value with no language file falls back to English. | machine |
| AC-5-3 | A language file in the user's config folder adds a language, and one with the code of a bundled language overrides single keys of it. | machine |
| AC-5-4 | A name is translated by matching string numbers between the game's English and localized string files; an unknown name is returned unchanged; English is returned as is. | machine |
| AC-5-5 | Switching the language in a page changes all text at once, and the choice is kept when moving between the list and a report. Player names recorded in the game stay as recorded. | human |

### US-6: Removing the recorder
* **Overview:** `uninstall` removes what `install` placed.
* **Acceptance criteria:**

| ID | Criterion | Judged by |
| :--- | :--- | :--- |
| AC-6-1 | `uninstall` removes the mod folder and the mod's entry from `mods/mod-status.json`, renumbers the remaining priorities, leaves other mods' entries as they are, and saves a copy of the file before changing it. | machine |
| AC-6-2 | `uninstall` stops without changing anything while the game is running. | machine |

---

## 6. Non-functional requirements
* **Performance:** The recording rule runs every 3 seconds and causes no stutter the player notices.
* **Safety:** No network connection at run time. In the game's folders only the tool's own mod folder, its entry in the mod list, and its own log files are written or moved (ADR-0005).
* **Compatibility:** Python 3.12 or later. macOS with the Steam version of the game. Windows by code, to be verified.

---

## 7. FEATURE split

| FEATURE | Content | Priority | Depends on | Reason for the split |
| :--- | :--- | :--- | :--- | :--- |
| F01 | Recorder: `a2log.xs`, building and placing the mod, removing it (US-1, US-6) | P0 | none | The only part that runs inside the game and writes into the game's folders |
| F02 | Collector: log format, splitting, pairing, storing (US-2) | P0 | F01 | Owns the log format on the reading side and the stored files |
| F03 | Analysis: report data from a log and a replay file (US-3) | P0 | F02 | Pure computation over stored files |
| F04 | Pages: report, list, languages (US-3, US-4, US-5) | P0 | F03 | Everything that runs in the browser, plus the language files |

---

## 8. Success metrics
* All machine-judged acceptance criteria are covered by tests that pass.
* The human-judged criteria (AC-1-4, AC-1-5, AC-3-5, AC-5-5) are confirmed in a real game on macOS.
