# ADR-0006: `view` collects new games first, and nothing is collected while a game is in progress

---

## 1. Context (コンテキスト)

After a game the user types two commands: `aoe2-recap collect` and then `aoe2-recap view` (BR-9 in `docs/BRD.md`). The aim is that `view` alone is enough.

`collect` runs `check_mod()`, then `collect()` (writes each game's log to `logs/`, moves the original file to `logs/raw/`, copies the replay), then `build()` for each collected game, then `build_index()`. `view` runs `build_index()`, prints the path of the list on standard output, and opens the list in the browser unless `--no-open` is given (`src/aoe2_recap/cli.py`).

If `view` collects, the user may run it during a game. `collect()` does not check whether a game is in progress. The game keeps appending to the log during a game, so moving the original file at that moment may split the record of that game. This has not been checked on a real machine.

The app often stays open after a game while the user reads the report, so whether the app is running does not tell whether a game is in progress. The recording script appends to the log every 3 seconds of game time during a game, so a log or a replay file that changes tells that a game is in progress.

---

## 2. Options (選択肢)

### DP-01: Collecting while a game is in progress
**Chosen: B**

#### Option A: Do not collect while the app is running
* **Not chosen:** The most common use is to read the report with the app still open after a game, and nothing could be collected then.

#### Option B: Watch the logs and the replay files for 5 seconds, and do not collect if one changes
* **Overview:** When there is a log of this tool in the game's folder (and, on macOS, the app is running), the size and last write time of the logs (`profile/*.xsdat`) and the replay files (`savegame/*.aoe2record`) are watched for 5 seconds, one dot per second. If anything changes, or a watched file vanishes, a game is in progress (a file that cannot be read at all is left out of the watching): `collect` prints that nothing was collected and ends, and `view` prints the same, then rebuilds the list and opens it. If nothing changes in 5 seconds, collecting goes on. When the app is not running (macOS), or there is no log to check, collecting goes on without watching.
* **Pros:** A game that has ended is collected even when the app is open. The recording script appends every 3 seconds of game time, so 5 seconds is enough to see a game in progress.
* **Cons:** It takes 5 seconds when there is a log and the app is running (always, outside macOS). A paused game and the first seconds of a game do not change the files, so they are not seen as in progress.

#### Option C: No protection
* **Not chosen:** It accepts a possible split record for a game with no way to recover it.

### DP-02: Role of the `collect` command
**Chosen: A**

#### Option A: Keep `collect` as it is
* **Overview:** `collect` collects, builds the reports of the collected games that have none and rebuilds the list. `view` does what `collect` does now, then what `view` does now. Both use the same collecting code.
* **Pros:** The collecting part does not change.

#### Option B: Make `collect` collect only
* **Not chosen:** `view` would need new code to find games without a report.

#### Option C: Add an option for collecting only
* **Not chosen:** It is an entry point nobody asked for.

### DP-03: Where `view` prints its progress
**Chosen: A**

#### Option A: Standard error
* **Overview:** In `view`, progress goes to standard error; standard output stays one line, the path of the list. The `collect` command keeps printing to standard output.
* **Pros:** E01 AC-4-3 says that `view --no-open` only prints the path. With one line on standard output this still holds, even though `view` now collects.

#### Option B: Standard output
* **Not chosen:** The output of `view --no-open` would no longer be only the path, so the published acceptance criterion E01 AC-4-3 would have to be replaced.

### DP-04: Collecting with `view --no-open`
**Chosen: A**

#### Option A: Always collect
* **Overview:** `--no-open` only skips the last step, opening the list. There is no option to skip collecting.
* **Pros:** One simple rule: `view` always collects.

#### Option B: Add `--no-collect`
* **Not chosen:** An extra option that nobody asked for.

#### Option C: No collecting with `--no-open`
* **Not chosen:** It makes an exception to "always collects".

### DP-05: When a report cannot be built, and games that have no report
**Chosen: A**

#### Option A: Say the failure in one line, go on with the rest, and build the reports that are missing every time
* **Overview:** After collecting, every collected game (a log and its replay file are in `logs/`) that lacks a report is built, not only the games collected now. A game has a report when both the page (`.html`) and the summary for the list (`.json`) are in `reports/`; if either is missing, the report is built. When the build of one game raises an exception, one line `Could not build the report of {log file name}: {exception type}: {message}` is printed, the rest are built, and `view` rebuilds the list and opens it. The failure is not remembered: that game still has no report, so it is tried again at the next `view` or `collect`. `rebuild` is not changed.
* **Pros:** One failed game does not stop the others or the list. The user does not need to know `rebuild`.
* **Cons:** A game that keeps failing is tried at every run, and its line is printed every time.

#### Option B: Add no new handling; a failure stops, and the rest is built with `rebuild`
* **Not chosen:** The most common use is to type `view` after a game. One failure would stop everything, and the user would have to know `rebuild` to get the other reports.

### DP-06: Logs that start in the middle of a game (a file written after a game was collected midway)
**Chosen: C**

#### Option A: Do nothing; only make the README and this ADR accurate
* **Not chosen:** The file without a header at the top is left out of collecting as a whole, so later games on the same map are silently no longer collected.

#### Option B: Only print a notice when a log cannot be collected
* **Not chosen:** The user would notice, but the games would still not be collected.

#### Option C: Collect the games from the first header on
* **Overview:** A file without a header at the top is treated as a log of this tool when it starts with a tick or a NEW record of this tool, complete records lead from there to a plausible header (version 1 to 100, 1 to 8 players, map width and height 1 to 1024), and the header is followed by the tick with count 0 that the script writes with it. The games from the first header on are collected as usual. The part before it (the rest of the game that was cut) does not become a report and stays in `logs/raw/` with the original file. `collect` prints `{file name} starts in the middle of a game. That part is not collected; it is kept in logs/raw/`. A file with no header anywhere is left in the game's folder, as before.
* **Pros:** Later games on the same map are collected. Nothing is deleted.
* **Cons:** The rule of "starts with this tool's header" of ADR-0005 is widened.

---

## 3. Decision (決定)

- [DP-01] Collecting while a game is in progress / 結果: 選択(B) / 根拠: Collecting moves a file the game is still writing, which may split the record of that game; a change of the logs or the replay files within 5 seconds shows a game in progress, and it still lets the user collect with the app open after a game.
- [DP-02] Role of the `collect` command / 結果: 選択(A) / 根拠: The collecting part stays as it is and `view` reuses it.
- [DP-03] Where `view` prints its progress / 結果: 選択(A) / 根拠: With one line on standard output, `view --no-open` still only prints the path (E01 AC-4-3).
- [DP-04] Collecting with `view --no-open` / 結果: 選択(A) / 根拠: `--no-open` only skips opening, so "view always collects" has no exception.
- [DP-05] When a report cannot be built, and games that have no report / 結果: 選択(A) / 根拠: Typing `view` after a game is the most common use; one failure must not stop the other reports or the list, and the user should not need `rebuild` to get them.
- [DP-06] Logs that start in the middle of a game / 結果: 選択(C) / 根拠: A file without a header at the top would be left out as a whole, and later games on the same map would silently stop being collected; collecting from the first header on loses nothing.

1. While a game is in progress, nothing is collected. A game is in progress when the logs of this tool in the game's folder or the replay files change while they are watched for 5 seconds (one dot per second), or when a watched file vanishes. A file that cannot be read at all is left out of the watching. The watching is done only when there is a log. On macOS the first line says whether the app is running (`Age of Empires II is running` / `Age of Empires II is not running`), and the watching is done only when it is running. Outside macOS the running check is not verified, so it is not used and not printed, and logs are always watched. When a game is in progress, `collect` prints that it did not collect and does nothing else. `view` prints that it did not collect, then rebuilds the list and opens it.
2. `collect` stays as it is: collect, build the reports of the games that have none, rebuild the list. `view` does what `collect` does now, then what `view` does now. Both use the same collecting code. In `view` the list is rebuilt once, and the closing line of `collect` (`List: ... (open it with: aoe2-recap view)`) is not printed.
3. In `view`, progress of collecting goes to standard error and standard output stays one line, the path of the list. The `collect` command keeps printing to standard output.
4. `view --no-open` also collects. It skips only opening the list. No option skips collecting.
5. After collecting, `view` and `collect` build the report of every collected game that has none (the page and the summary for the list are not both in `reports/`), not only the games collected now. When the build of one game raises an exception, they print `Could not build the report of {log file name}: {exception type}: {message}`, go on with the rest, and `view` rebuilds the list and opens it. The failure is not remembered, so the game is tried again at the next run. Only the exception of the report build is caught; the failures of `check_mod()` and `collect()` and the exit when the game's user folder is not found stop as before. When nothing is collected because a game is in progress, no report is built. `rebuild` is not changed.
6. A file in the game's folder without a header at the top also counts as a log of this tool when it starts with a tick or a NEW record of this tool, complete records lead from there to a plausible header (version 1 to 100, 1 to 8 players, map width and height 1 to 1024), and the header is followed by the tick with count 0 that the script writes with it. The games from the first header on are collected as usual. The part before the first header is not collected; the original file is kept in `logs/raw/`, and `collect` prints `{file name} starts in the middle of a game. That part is not collected; it is kept in logs/raw/`. A file with no header anywhere has no game to collect and is left in the game's folder.

This adds one rule to the ownership rules of ADR-0005: collecting is not done while a game is in progress. It also widens rule 3 of ADR-0005 ("`collect` handles only `.xsdat` files that start with this tool's header record") to the files of decision 6. It does not overturn ADR-0005.

---

## 5. Consequences (結果)

* **Positive:** The steps after a game become one command. The rule of not touching the game's folders while a game is in progress now covers collecting, not only `uninstall`. One report that cannot be built does not stop the others or the list, and a game without a report is built at the next run without the user knowing `rebuild`.
* **Accepted costs:** A game whose report keeps failing is tried again at every run, and its line is printed every time. The `collect` command changes by this much too. Where the game's folder cannot be found, `view` used to open a past list; after this change it ends with an error. While a game is paused (also when it stops because the game window is in the background), and for about 20 seconds after it starts (the recording script is scanning and has not begun to append), the files do not change, so the game is not seen as in progress. Collecting then moves the log to `logs/raw/`, and the rest of that game is written to a new file without the header. The rest of that game does not become a report; it stays in `logs/raw/`. Later games on the same map are written to the same file and are collected (not checked on a real machine). The README tells the user not to run the commands then. When there is a log and the app is running, `view` and `collect` take 5 seconds. All the logs are watched together, so one change in any of them stops collecting. The running check (`_game_running`) is verified only on macOS, so outside macOS it is not used and not printed, and the logs are always watched when there is one. `view --no-open` and `collect` become almost the same. Whether moving the log during a game really splits the record has not been checked on a real machine.
* **Affected parts:** `src/aoe2_recap/cli.py` (`main`, `collect`), `tests/commands/test_cli.py`, `README.md` and `README_ja.md`, `docs/architecture.md`, BR-9 in `docs/BRD.md` (its target of 2 commands is now met with 1; the BRD itself is not changed).
