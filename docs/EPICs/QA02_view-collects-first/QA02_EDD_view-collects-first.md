# EDD: view-collects-first

QA02. `view` collects new games and builds their reports before it opens the list, and nothing is collected while a game is in progress. A game is in progress when the tool's logs or the replay files in the game's folder change while they are watched for 5 seconds. Requirements are in `docs/EPICs/QA02_view-collects-first/QA02_PRD_view-collects-first.md`.

---

## 1. Requirements

| ID | Covered by this EDD |
|---|---|
| US-1 | All (AC-1-1 to AC-1-3) |
| US-2 | All (AC-2-1, AC-2-2) |
| US-3 | All (AC-3-1 to AC-3-4) |
| US-4 | All (AC-4-1) |

---

## 2. Approach

- Add one function, `collect_and_build()`, that holds the collecting steps now written in the `collect` branch of `main()`, with the check of a game in progress in front. Both `collect` and `view` call it.
- Add `game_in_progress()`, with the helpers `_our_logs()` and `_watched_state()` and the constant `CHECK_SECONDS = 5`. It watches the size and last write time of the tool's logs and of the replay files, one second at a time, and stops at the first change. `_game_running()` only decides whether the watching is needed.
- `view` calls it with standard output redirected to standard error, so its standard output stays one line.
- Not touched: `collect()`, `check_mod()`, `build()`, `build_index()`, the arguments of every command, the output text of `collect`.
- Risk: a paused game and the first seconds of a game do not change the files, so they are not seen as in progress; the running check is unverified on Windows and is not used there; where the game's user folder cannot be found `view` now ends with an error (all in ADR-0006, Consequences).

---

## 3. Scope of change (影響範囲)

- `src/aoe2_recap/cli.py`: add `CHECK_SECONDS`, `_our_logs()`, `_watched_state()`, `game_in_progress()` and `collect_and_build()` after `build_index()` and before `main()`; change the `collect` and `view` branches of `main()`; add `import contextlib`.
- `tests/commands/test_cli.py`: add tests for QA02; fix `_game_running` in the `user` fixture.
- `README.md`, `README_ja.md`, `docs/architecture.md`, `docs_ja/architecture.md`: describe the new behaviour.

No new module and no new dependency.

---

## 4. Public interface

- `game_in_progress() -> bool`
    - Decides whether a game is being played now. Constant: `CHECK_SECONDS = 5`.
    - Not on Windows and the app is not running (`_game_running()` is false): prints `The game is not running` and returns `False` without watching.
    - The app is running (or the OS is Windows) and there is no log of this tool in `profile/` (`_our_logs()` is empty): prints `The game is running, but there is no log to check` and returns `False` without watching. On Windows it prints nothing in this case.
    - Otherwise takes the size and last write time of the logs (`profile/*.xsdat` of this tool) and of the replay files (`savegame/*.aoe2record`), prints `Checking whether a game is in progress`, then `CHECK_SECONDS` times calls `time.sleep(1)`, prints one `.` and compares with the first state. At the first change it ends the line and returns `True`. If nothing changed, it ends the line and returns `False`.
    - Windows: the check of whether the app is running is unverified, so it is not used; logs in the folder are always watched.
    - Prints to standard output (in `view` the output goes to standard error). Exceptions: none caught.
- `collect_and_build() -> bool`
    - Calls `game_in_progress()` first. If it returns `True`, prints `Not collecting: a game is in progress. Run again after the game ends` and returns `False`; it does not call `check_mod()`, moves no file and builds no report.
    - Otherwise calls `check_mod()`, `collect()`, and `build()` for each collected log, and returns `True`.
    - Prints to standard output. It takes no argument for the destination.
    - Exceptions: none caught. Exceptions and `SystemExit` from `check_mod()`, `collect()`, `build()` and `user_dir()` propagate as they do in `collect` today.
- `main()`, command `collect`: `if collect_and_build(): print(f'List: {build_index()} (open it with: aoe2-recap view)')`. While a game is in progress no list is built; the exit code is 0.
- `main()`, command `view` (arguments unchanged: `--no-open`): inside `contextlib.redirect_stdout(sys.stderr)` it calls `collect_and_build()` and `index = build_index()` (the list is rebuilt even while a game is in progress). Outside it, prints `index` to standard output and, unless `--no-open`, calls `webbrowser.open(index.as_uri())`.
- `collect()`, `check_mod()`, `build()`, `build_index()`: no change, and `collect()` does not check whether a game is in progress.

---

## 5. Considerations

- Error handling: a failure inside `collect_and_build()` stops `view` as it stops `collect` today; the list is not opened (ADR-0006 DP-05).
- Compatibility: the output text and destination of `collect` are unchanged. `view --no-open` still prints only the path on standard output (E01 AC-4-3).
- Safety: the game's folders are not written while a game is in progress (ADR-0005, ADR-0006).
- Time: with the app running and a log in the folder, `view` and `collect` take 5 seconds unless a change ends the watching sooner. All the logs are watched together, so one change in any of them stops collecting.
- Known gap: a paused game and the first seconds of a game (about 20 seconds) do not change the files. Collecting then moves the log, and the rest of that game goes to a file without the header (not checked on a real machine). The READMEs tell the player not to run the commands then.

---

## 6. Test policy (テストの方針)

All tests fix `_game_running` with `monkeypatch` so that the result does not depend on whether the game runs on the development machine: the `user` fixture sets it to `False`, and the cases that watch set it to `True`. Tests replace `time.sleep` and do not wait. A game in progress is shown by a function that, at each wait, appends to the log (or to the replay file); `_playing` does this for the log, and `_idle` is a game that is running but writes nothing. Each docstring names the criterion (`QA02 AC-n-m`).

| AC | Method | Main points |
|---|---|---|
| AC-1-1 | unit | Replace `check_mod`, `collect`, `build`, `build_index` and `webbrowser.open` with recorders; the call order is as required. |
| AC-1-2 | unit | `view --no-open` moves the log into `logs/` and builds the report; `webbrowser.open` is not called; the parser rejects an option that skips collecting. |
| AC-1-3 | unit | With `capsys`, standard output of `view --no-open` is the one path line; `Collected:` and `No logs to collect` are on standard error. |
| AC-2-1 | unit | `collect` collects the log, builds the report and the list, and prints progress and the `List:` line to standard output; the existing `collect` tests still pass. |
| AC-2-2 | unit | Replace `collect_and_build`; both `collect` and `view` call it. |
| AC-3-1 | unit | In progress (`_playing`): `collect` prints the notice to standard output; the profile log stays, `logs/` gains nothing, no report and no `index.html`. |
| AC-3-2 | unit | In progress (`_playing`): `view` prints the notice to standard error, leaves the profile log, rebuilds the list and calls `webbrowser.open`; with `--no-open` standard output is the path only. |
| AC-3-3 | unit | A log that grows at the first wait: `game_in_progress()` returns `True` after one wait and one dot. No change (`_idle`): `CHECK_SECONDS` waits of 1 second and as many dots after `Checking whether a game is in progress`, then the log is collected; in `view` the line is on standard error and standard output is the path. A replay file that grows also stops the collecting. |
| AC-3-4 | unit | App not running: no wait, the line `The game is not running`, the log is collected. App running and no log: no wait, the line `The game is running, but there is no log to check`, then `No logs to collect`. Windows (`WINDOWS` set to `True`, `_game_running` made to fail the test if called): the log is watched for `CHECK_SECONDS` waits. |
| AC-4-1 | human | Read the four documents. No test. |

The existing `test_view_no_open_only_prints_the_path` (E01 AC-4-3) and `test_view_opens_the_list_in_the_browser` are expected to pass with only the `_game_running` fix; if not, find the reason before changing them.

---

## 8. Decisions

| Decision | Reference |
|---|---|
| Not collecting while a game is in progress, decided by watching the logs and the replay files for 5 seconds; `collect` unchanged; progress of `view` on standard error; `--no-open` still collects; no new handling of a failure | `docs/ADR/ADR-0006_view-collects-first.md` |
| The tool writes only its own files in the game's folders | ADR-0005 |

---

## 9. Effect on lasting documents

| Document | Effect |
|---|---|
| `architecture.md` (map) | Changed: the description of `view` and `collect` follows the new behaviour and the check of a game in progress (also `docs_ja/architecture.md`). |
| `README.md` (map) | Changed: the usage drops the `collect` step; the command table says `view` collects first (also `README_ja.md`). |
| Work item PRD | None: the PRD already states this behaviour. |
