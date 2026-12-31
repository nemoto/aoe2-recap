# EDD: view-collects-first

QA02. `view` collects new games and builds the reports that are missing before it opens the list, and nothing is collected while a game is in progress. A game is in progress when the tool's logs or the replay files in the game's folder change while they are watched for 5 seconds. Requirements are in `docs/EPICs/QA02_view-collects-first/QA02_PRD_view-collects-first.md`.

---

## 1. Requirements

| ID | Covered by this EDD |
|---|---|
| US-1 | All (AC-1-1 to AC-1-5) |
| US-2 | All (AC-2-1 to AC-2-3) |
| US-3 | All (AC-3-1 to AC-3-5) |
| US-4 | All (AC-4-1) |

---

## 2. Approach

- Add one function, `collect_and_build()`, that holds the collecting steps now written in the `collect` branch of `main()`, with the check of a game in progress in front. After `collect()` it builds the report of every paired log (`paired_logs()`) that has no page and summary in `reports/`, and says a failed build in one line instead of stopping. Both `collect` and `view` call it.
- Add `game_in_progress()`, with the helper `_watched_state()` and the constants `CHECK_SECONDS = 5` and `MAC`. It watches the size and last write time of the tool's logs and of the replay files, one second at a time, and stops at the first change. A file that vanishes counts as a change; a file that cannot be read at all is left out. `_game_running()` is used only on macOS, to decide whether the watching is needed.
- `view` calls it with standard output redirected to standard error, so its standard output stays one line.
- Add `first_header(ints)` to `logfile.py`, and use it in `is_our_log()` and at the top of `collect()` so that a log that starts in the middle of a game is collected from its first header on (ADR-0006 DP-06).
- Not touched: `check_mod()`, `build()`, `build_index()`, `rebuild`, the arguments of every command, the output text of `collect` apart from the one line for a log that starts in the middle of a game. Of `collect()` only the start is changed, in the two places above.
- Risk: a paused game and the first seconds of a game do not change the files, so they are not seen as in progress, and the rest of that game stays in `logs/raw/`; the running check is verified only on macOS and is not used elsewhere; where the game's user folder cannot be found `view` now ends with an error (all in ADR-0006, Consequences).

---

## 3. Scope of change (影響範囲)

- `src/aoe2_recap/cli.py`: add `CHECK_SECONDS`, `MAC`, `_watched_state()`, `game_in_progress()` and `collect_and_build()` after `build_index()` and before `main()`; change the `collect` and `view` branches of `main()`; add `import contextlib`; change `is_our_log()` and the start of `collect()` (the line for a log that starts in the middle of a game).
- `src/aoe2_recap/logfile.py`: add `first_header()`.
- `tests/commands/test_cli.py`: add tests for QA02; fix `_game_running` and `MAC` in the `user` fixture.
- `README.md`, `README_ja.md`, `docs/architecture.md`, `docs_ja/architecture.md`: describe the new behaviour.

No new module and no new dependency.

---

## 4. Public interface

- `logfile.first_header(ints) -> int | None`
    - Reads the records of `ints` from the start and returns the index of the first header record (kind `HEADER`, number 0). Returns `None` when there is none, or when an unknown kind or a record cut short is met before one.
- `is_our_log(path) -> bool`
    - `True` when the file starts with a header (kind 0) with version 1 to 100 and 1 to 8 players. Also `True` when the top is a tick or a NEW record, `first_header()` finds a header after complete records, that header has a plausible version, player count and map size (width and height 1 to 1024), and it is followed by a tick record with count 0 (the script writes the two together). `False` for a file shorter than 12 bytes, a file with no header, and any other file.
- `_watched_state() -> dict | None`
    - The size and last write time (`st_size`, `st_mtime_ns`) by file name, for the logs of this tool in `profile/` and the replay files in `savegame/`. `None` when there is no log of this tool. A file that raises `OSError` when it is read is left out, so a file that stays unreadable is no change and a file that vanishes is one.
- `game_in_progress() -> bool`
    - Decides whether a game is being played now. Constants: `CHECK_SECONDS = 5`, `MAC = sys.platform == 'darwin'`.
    - On macOS (`MAC`), it first prints whether the app is running (`_game_running()`): `Age of Empires II is not running`, and then returns `False` without watching, or `Age of Empires II is running`. Outside macOS this line is not printed and `_game_running()` is not called.
    - There is no log of this tool in `profile/` (`_watched_state()` is `None`): returns `False` without watching.
    - Otherwise prints `Checking whether a game is in progress`, then up to `CHECK_SECONDS` times calls `time.sleep(1)`, prints one `.` and compares `_watched_state()` with the first state. At the first change it ends the line and returns `True`. If nothing changed, it ends the line and returns `False`. When the first `_watched_state()` is `None` (no log), it returns `False` without watching.
    - Outside macOS the check of whether the app is running is unverified, so it is not used; logs in the folder are always watched.
    - Prints to standard output (in `view` the output goes to standard error). Exceptions: an `OSError` from a watched file is handled in `_watched_state()` as above; others are not caught.
- `collect_and_build() -> bool`
    - Calls `game_in_progress()` first. If it returns `True`, prints `Not collecting: a game is in progress. Run again after the game ends` and returns `False`; it does not call `check_mod()`, moves no file and builds no report.
    - Otherwise calls `check_mod()` and `collect()`, then `build()` for each log of `paired_logs()` (logs in `logs/` that have their replay file, oldest first) that lacks `reports/{stem}.html` or `reports/{stem}.json`, and returns `True`.
    - When `build()` raises an `Exception`, prints `Could not build the report of {log file name}: {exception type}: {message}` and goes on with the next log. Nothing is remembered, so the log is tried again at the next call.
    - Prints to standard output. It takes no argument for the destination.
    - Exceptions: only an `Exception` from `build()` is caught. Exceptions and `SystemExit` from `check_mod()`, `collect()` and `user_dir()` propagate as they do in `collect` today.
- `paired_logs()`: no change. `rebuild` keeps calling `build()` for each of its logs without catching.
- `main()`, command `collect`: `if collect_and_build(): print(f'List: {build_index()} (open it with: aoe2-recap view)')`. While a game is in progress no list is built; the exit code is 0.
- `main()`, command `view` (arguments unchanged: `--no-open`): inside `contextlib.redirect_stdout(sys.stderr)` it calls `collect_and_build()` and `index = build_index()` (the list is rebuilt even while a game is in progress). Outside it, prints `index` to standard output and, unless `--no-open`, calls `webbrowser.open(index.as_uri())`.
- `collect()`: for each log in `profile/` that `is_our_log()` accepts, when `first_header(ints)` is not 0 it prints `{file name} starts in the middle of a game. That part is not collected; it is kept in logs/raw/`, then goes on as before (the games from the first header on are collected, and the original file is moved to `logs/raw/`). It does not check whether a game is in progress.
- `check_mod()`, `build()`, `build_index()`: no change.

---

## 5. Considerations

- Error handling: a report that cannot be built is said in one line and does not stop `view` or `collect`; `view` still rebuilds and opens the list. The failures of `check_mod()` and `collect()` and the exit when the game's user folder is not found stop them as before (ADR-0006 DP-05). A game that keeps failing is tried and reported at every run.
- Compatibility: the output text and destination of `collect` are unchanged. `view --no-open` still prints only the path on standard output (E01 AC-4-3).
- Safety: the game's folders are not written while a game is in progress (ADR-0005, ADR-0006).
- Time: with a log in the folder and the app running (always, outside macOS), `view` and `collect` take 5 seconds unless a change ends the watching sooner. All the logs are watched together, so one change in any of them stops collecting.
- Known gap: a paused game (also one that has stopped because the game window is in the background) and the first seconds of a game (about 20 seconds) do not change the files. Collecting then moves the log, and the rest of that game goes to a new file without the header. That part does not become a report and stays in `logs/raw/`; later games on the same map are written to the same file and are collected (not checked on a real machine). The READMEs tell the player not to run the commands then.

---

## 6. Test policy (テストの方針)

All tests fix `_game_running` with `monkeypatch` so that the result does not depend on whether the game runs on the development machine: the `user` fixture sets it to `False`, and the cases that watch set it to `True`. The `user` fixture also sets `MAC` to `True`, so that the result does not depend on the system the tests run on. Tests replace `time.sleep` and do not wait. A game in progress is shown by a function that, at each wait, appends to the log (or to the replay file); `_playing` does this for the log, and `_idle` is a game that is running but writes nothing. Each docstring names the criterion (`QA02 AC-n-m`).

| AC | Method | Main points |
|---|---|---|
| AC-1-1 | unit | Replace `check_mod`, `collect`, `paired_logs`, `build`, `build_index` and `webbrowser.open` with recorders; the call order is as required. A failure of `collect()` is not caught: the list is neither rebuilt nor opened. |
| AC-1-2 | unit | `view --no-open` moves the log into `logs/` and builds the report; `webbrowser.open` is not called; the parser rejects an option that skips collecting. |
| AC-1-3 | unit | With `capsys`, standard output of `view --no-open` is the one path line; `Collected:` and `No logs to collect` are on standard error. |
| AC-1-4 | unit | Two collected games, one with its page and summary and one without: only the one without is built, though it was not collected now. A game with the page but no summary is built. |
| AC-1-5 | unit | `build()` raises for one game: its line is on standard error, the other game is built, standard output is the path and the browser is opened. With a `build()` that fails once, two runs of `collect` build the game at the second run and print the line once. |
| AC-2-1 | unit | `collect` collects the log, builds the report and the list, and prints progress and the `List:` line to standard output; the existing `collect` tests still pass. |
| AC-2-2 | unit | Replace `collect_and_build`; both `collect` and `view` call it. |
| AC-2-3 | unit | A log that starts with the tail of a game and has a header after it: `collect()` collects the games from the header on, prints the `starts in the middle of a game` line, and keeps the whole original in `logs/raw/`. A file with no header stays in the game's folder and `No logs to collect` is printed. The part before the header may start with any record of the tool (a tick, or a NEW record written during the scan). `is_our_log()` refuses files whose top is not a header and that have no plausible header after complete records. |
| AC-3-1 | unit | In progress (`_playing`): `collect` prints the notice to standard output; the profile log stays, `logs/` gains nothing, no report and no `index.html`. |
| AC-3-2 | unit | In progress (`_playing`): `view` prints the notice to standard error, leaves the profile log, rebuilds the list and calls `webbrowser.open`; with `--no-open` standard output is the path only. |
| AC-3-3 | unit | A log that grows at the first wait: `game_in_progress()` returns `True` after one wait and one dot. No change (`_idle`): `CHECK_SECONDS` waits of 1 second and as many dots after `Checking whether a game is in progress`, then the log is collected; in `view` the line is on standard error and standard output is the path. A replay file that grows also stops the collecting. |
| AC-3-4 | unit | App not running: no wait, the line `Age of Empires II is not running`, the log is collected. App running and no log: no wait, the line `Age of Empires II is running`, then `No logs to collect`. Outside macOS (`MAC` set to `False`, `_game_running` made to fail the test if called): the log is watched for `CHECK_SECONDS` waits. |
| AC-3-5 | unit | A watched replay file that is removed at the first wait: a game is in progress, nothing is collected and no error is raised. A replay file that cannot be read before and after (a dangling link): it is no change, and the log is collected. |
| AC-4-1 | human | Read the four documents. No test. |

The existing `test_view_no_open_only_prints_the_path` (E01 AC-4-3) and `test_view_opens_the_list_in_the_browser` are expected to pass with only the `_game_running` fix; if not, find the reason before changing them.

---

## 8. Decisions

| Decision | Reference |
|---|---|
| Not collecting while a game is in progress, decided by watching the logs and the replay files for 5 seconds; `collect` unchanged except that it also takes the games of a log that starts in the middle of a game; progress of `view` on standard error; `--no-open` still collects; a failed report is said in one line, the rest is built and the missing reports are tried at every run (DP-01 to DP-06) | `docs/ADR/ADR-0006_view-collects-first.md` |
| The tool writes only its own files in the game's folders | ADR-0005 |

---

## 9. Effect on lasting documents

| Document | Effect |
|---|---|
| `architecture.md` (map) | Changed: the description of `view` and `collect` follows the new behaviour and the check of a game in progress (also `docs_ja/architecture.md`). |
| `README.md` (map) | Changed: the usage drops the `collect` step; the command table says `view` collects first (also `README_ja.md`). |
| Work item PRD | None: the PRD already states this behaviour. |
