# Work item requirements (PRD)
**Work item:** QA02 `view` collects first

---

## 1. Document information
| Item | Content |
| :--- | :--- |
| Related BRD | `docs/BRD.md` (BR-9, BR-12, BR-13) |
| Decisions | `docs/ADR/ADR-0006_view-collects-first.md` |

---

## 2. Problem and purpose

### 2.1 Problem
After a game, the player needs two commands to see the report: `aoe2-recap collect` and then `aoe2-recap view` (BR-9). A player who types `view` and forgets `collect` does not see the new game in the list.

### 2.2 Goal and success indicators

| Indicator | Target | How it is measured |
| :--- | :--- | :--- |
| Steps from the end of a game to the report | 1 command | `view`; the usage in `README.md` has no `collect` step |

### 2.3 Target users
The same players as E01: single-player skirmish on the Steam version of the game, on macOS or Windows, who can run commands in a terminal.

---

## 3. Scope

### 3.1 In scope
- `view` collects new games, builds their reports and rebuilds the list, then opens the list
- Not collecting while a game is in progress
- `README.md`, `README_ja.md`, `docs/architecture.md` and `docs_ja/architecture.md` describe the new behaviour

### 3.2 Out of scope
- Making `collect` collect only
- An option to skip collecting
- Skipping a failed game and carrying on
- Verifying the check of whether the app is running on a real Windows machine (it is not used there)
- Telling a paused game, and a game in its first seconds, from a game in progress

---

## 4. User stories and requirements (要件)

| ID | User story | Priority |
| :--- | :--- | :--- |
| US-1 | As a player, I want `view` to collect new games before it opens the list, so that one command takes me from the end of a game to the report. | P0 |
| US-2 | As a player, I want `collect` to stay as it is, so that what I know of it still holds. | P0 |
| US-3 | As a player, I want nothing collected while a game is in progress, so that the game's folders are not changed during a game. | P0 |
| US-4 | As a player, I want the documents to describe the new behaviour, so that I do not type two commands out of habit. | P1 |

---

## 5. Details and acceptance criteria (受入)

### US-1: `view` collects first
* **Overview:** `view` does what `collect` does now (check the mod, collect the logs, build the reports of the collected games, rebuild the list), then what `view` does now (open the list). Progress goes to standard error so that standard output stays one line (E01 AC-4-3). Decisions: ADR-0006 DP-03, DP-04.
* **Acceptance criteria:**

| ID | Criterion | Judged by |
| :--- | :--- | :--- |
| AC-1-1 | `view` runs, in this order, the mod check, collecting, the build of each collected game's report, the rebuild of the list, and opening the list. | machine |
| AC-1-2 | `view --no-open` collects in the same way and skips only opening the list. No option skips collecting. | machine |
| AC-1-3 | In `view`, the progress of collecting (for example `Collected: ...` and `No logs to collect`) goes to standard error, and standard output is one line: the path of the list. | machine |

### US-2: `collect` stays as it is
* **Overview:** `collect` keeps its steps and prints to standard output. It and `view` use the same collecting code. Decision: ADR-0006 DP-02.
* **Acceptance criteria:**

| ID | Criterion | Judged by |
| :--- | :--- | :--- |
| AC-2-1 | `collect` checks the mod, collects the logs, builds the reports of the collected games and rebuilds the list, and prints its progress to standard output. | machine |
| AC-2-2 | `collect` and `view` call the same function for collecting. | machine |

### US-3: Nothing is collected while a game is in progress
* **Overview:** A game is in progress when the size or last write time of the tool's logs (`profile/*.xsdat`) or of the replay files (`savegame/*.aoe2record`) in the game's folder changes while they are watched for 5 seconds. The recording script appends every 3 seconds of game time during a game. All the logs are watched together. Decision: ADR-0006 DP-01.
* **Acceptance criteria:**

| ID | Criterion | Judged by |
| :--- | :--- | :--- |
| AC-3-1 | While a game is in progress, `collect` prints `Not collecting: a game is in progress. Run again after the game ends` and ends; no file is moved or copied, and no report or list is built. | machine |
| AC-3-2 | While a game is in progress, `view` prints on standard error that it did not collect, rebuilds the list and opens it; with `--no-open` it prints the path instead of opening. | machine |
| AC-3-3 | When the app is running and the game's folder has a log of this tool, the command prints `Checking whether a game is in progress` and watches the logs and the replay files for 5 seconds, with one dot per second. If nothing changes, collecting goes on; if something changes, the watching ends there and a game is in progress. | machine |
| AC-3-4 | When the watching is not needed, the command prints one line and goes on without watching: `The game is not running` when the app is not running, and `The game is running, but there is no log to check` when the app is running and there is no log of this tool. On Windows the check of whether the app is running is not used: the logs are always watched when there is one, and no line is printed when there is none. | machine |

### US-4: Documents
* **Overview:** The usage and the command table in the READMEs and the description in the architecture document follow the new behaviour, in English and in Japanese.
* **Acceptance criteria:**

| ID | Criterion | Judged by |
| :--- | :--- | :--- |
| AC-4-1 | The usage and the command table of `README.md` and `README_ja.md` and the architecture documents `docs/architecture.md` and `docs_ja/architecture.md` state that `view` collects first, that `collect` is unchanged, and that nothing is collected while a game is in progress. | human |

---

## 6. Non-functional requirements
* **Safety:** In the game's folders only the tool's own mod folder, its entry in the mod list and its own log files are written or moved (ADR-0005), and this is not done while a game is in progress (ADR-0006). Logs are never deleted (BR-13).
* **Compatibility:** The same as E01. The check of whether the app is running is not verified on Windows, so it is not used there.
* **Time:** When the app is running and there is a log, `view` and `collect` take 5 seconds.

---

## 7. Success metrics
* All machine-judged acceptance criteria are covered by tests that pass.
* The human-judged criterion (AC-4-1) is confirmed by reading the four documents.

---

## Notes
* A failure of collecting inside `view` has no new handling; it stops in the same way as `collect` does today (ADR-0006 DP-05). Where the game's folder cannot be found, `view` now ends with an error instead of opening a past list.
* While a game is paused, and for about 20 seconds after it starts (the recording script is scanning and has not begun to append), the files do not change, so the game is not seen as in progress. Collecting then moves the log to `logs/raw/`, and the rest of that game is written to a file without the header, which is not collected (not checked on a real machine). The READMEs tell the player not to run the commands then (ADR-0006, Consequences).
* BR-9 in `docs/BRD.md` sets 2 commands as the target. After this work item 1 command is enough; the BRD itself is not changed.
