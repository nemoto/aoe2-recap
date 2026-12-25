# BRD: aoe2-recap

> This file is the business requirements document of the whole project.
> Items are identified by `BR-{n}`. An item is revised by appending a successor item marked `(supersedes: old ID)`; existing lines are not changed.
> Section 9 (work items) only receives new rows.

---

## 1. Project overview

| Item | Content |
| :--- | :--- |
| Project name | aoe2-recap |
| Repository | aoe2-recap |
| Audience | Players of Age of Empires II: Definitive Edition who want to review their single-player games, and developers of this tool |
| Created | 2026-12-25 |

---

## 2. Problem and background

- [BR-1] After a game, the game shows per-player statistics and timelines, but not where and when units fought, which army was lost where, or how territory moved. To see that, the replay has to be watched again from the start.
- [BR-2] The replay file (`.aoe2record`) holds the orders given to units, not their positions, hit points or deaths. A tool outside the game cannot know what actually happened on the map from the replay file alone.

---

## 3. Goals

- [BR-3] After a game, the player gets a report of the whole game with two commands: the positions of all units and buildings over time on a map, battles, losses, and the growth of resources and armies.
- [BR-4] Recording works on the game's standard maps in single-player skirmish, without changing how the game is set up or played apart from one setting.
- [BR-5] The report can be read in English and in Japanese, and another language can be added without changing the program.

---

## 4. Users and stakeholders

| ID | Role | Who | Responsibility |
| :--- | :--- | :--- | :--- |
| BR-6 | Player | People who play single-player skirmish on macOS or Windows (Steam) | Install the tool, play with the recorder, read the reports |
| BR-7 | Maintainer | The repository owner | Keep the tool working across game updates, decide what goes in |

---

## 5. KPI

| ID | Indicator | Target and how it is measured |
| :--- | :--- | :--- |
| BR-8 | Length of game recorded to the end | A 3-player game of 75 minutes is recorded from start to end. Measured by the duration printed by `aoe2-recap collect` against the game's own clock |
| BR-9 | Steps after a game | 2 commands (`collect`, `view`) from the end of a game to the report on screen |
| BR-10 | Report size | The report of a 75-minute, 3-player game is one HTML file of 2 MB or less |

---

## 6. Non-functional requirements

| ID | Category | Expected level |
| :--- | :--- | :--- |
| BR-11 | Performance | Recording runs every 3 seconds during a game and causes no stutter the player notices |
| BR-12 | Privacy and safety | The tool makes no network connection at run time. In the game's folders it writes only its own mod folder, removes only its own entry from the mod list, and moves only log files written by its own script |
| BR-13 | Data retention | Collected logs and the original log files are never deleted by the tool. Reports can be rebuilt from the logs at any time |
| BR-14 | Compatibility | macOS with the Steam version of the game. Python 3.12 or later. Windows is supported by the code and is to be verified |
| BR-15 | Offline use | A report is a single HTML file that opens from disk without a server and without loading anything from the network |

---

## 7. Constraints and assumptions

### 7.1 Constraints

- [BR-16] Only mechanisms the game provides for user content are used: XS scripts and local mods. No memory reading, no hooks into the game process.
- [BR-17] An XS script can write only to `profile/<map name>.xsdat` in the game's user folder. The script cannot choose the file name, and it cannot write when the map was picked with "Random".
- [BR-18] A game played with a data mod does not count toward achievements.
- [BR-19] The recorder mod contains a copy of the game's own data folder, so it must be made again after every game update.

### 7.2 Assumptions

- [BR-20] The player has the Steam version of the game and can install uv.
- [BR-21] The game keeps loading `Effects.xs` from a data mod and keeps calling `EffectFunction2` at the start of a game.

---

## 8. Risks

| ID | Risk | Impact | Countermeasure |
| :--- | :--- | :--- | :--- |
| BR-22 | A game update changes `Effects.xs` or the data files, and the mod no longer matches the game | High | `install` checks the hook it relies on and stops with a message when it is missing. `collect` detects that the game files changed and asks for `install` |
| BR-23 | A game update changes the replay file format and the header cannot be read | Medium | The parser library is pinned to one version and patched in one module (`reader.py`). Logs are kept, so reports can be rebuilt after a fix |
| BR-24 | The log file hits a size limit in a very long game. The limit is not documented; a 75-minute, 3-player game is expected to produce a log of about 1 MB | Medium | Positions are written only when a unit has moved, and objects that never matter (flags, terrain) are not tracked |

---

## 9. Work items

| ID | Name | Business requirements |
| :--- | :--- | :--- |
| E01 | Post-game report (first release) | BR-3, BR-4, BR-5 |
