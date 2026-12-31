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
- Not collecting while the game is running
- `README.md`, `README_ja.md`, `docs/architecture.md` and `docs_ja/architecture.md` describe the new behaviour

### 3.2 Out of scope
- Making `collect` collect only
- An option to skip collecting
- Skipping a failed game and carrying on
- Verifying the running check on a real Windows machine

---

## 4. User stories and requirements (要件)

| ID | User story | Priority |
| :--- | :--- | :--- |
| US-1 | As a player, I want `view` to collect new games before it opens the list, so that one command takes me from the end of a game to the report. | P0 |
| US-2 | As a player, I want `collect` to stay as it is, so that what I know of it still holds. | P0 |
| US-3 | As a player, I want nothing collected while the game is running, so that the game's folders are not changed during a game. | P0 |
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

### US-3: Nothing is collected while the game is running
* **Overview:** The running check is the one `uninstall` uses. Decision: ADR-0006 DP-01.
* **Acceptance criteria:**

| ID | Criterion | Judged by |
| :--- | :--- | :--- |
| AC-3-1 | While the game is running, `collect` prints that it did not collect and ends; no file is moved or copied, and no report or list is built. | machine |
| AC-3-2 | While the game is running, `view` prints on standard error that it did not collect, rebuilds the list and opens it; with `--no-open` it prints the path instead of opening. | machine |

### US-4: Documents
* **Overview:** The usage and the command table in the READMEs and the description in the architecture document follow the new behaviour, in English and in Japanese.
* **Acceptance criteria:**

| ID | Criterion | Judged by |
| :--- | :--- | :--- |
| AC-4-1 | The usage and the command table of `README.md` and `README_ja.md` and the architecture documents `docs/architecture.md` and `docs_ja/architecture.md` state that `view` collects first, that `collect` is unchanged, and that nothing is collected while the game is running. | human |

---

## 6. Non-functional requirements
* **Safety:** In the game's folders only the tool's own mod folder, its entry in the mod list and its own log files are written or moved (ADR-0005), and this is not done while the game is running (ADR-0006). Logs are never deleted (BR-13).
* **Compatibility:** The same as E01. The running check on Windows is not verified.

---

## 7. Success metrics
* All machine-judged acceptance criteria are covered by tests that pass.
* The human-judged criterion (AC-4-1) is confirmed by reading the four documents.

---

## Notes
* A failure of collecting inside `view` has no new handling; it stops in the same way as `collect` does today (ADR-0006 DP-05). Where the game's folder cannot be found, `view` now ends with an error instead of opening a past list.
* BR-9 in `docs/BRD.md` sets 2 commands as the target. After this work item 1 command is enough; the BRD itself is not changed.
