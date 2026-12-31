# EDD: view-collects-first

QA02. `view` collects new games and builds their reports before it opens the list, and nothing is collected while the game is running. Requirements are in `docs/EPICs/QA02_view-collects-first/QA02_PRD_view-collects-first.md`.

---

## 1. Requirements

| ID | Covered by this EDD |
|---|---|
| US-1 | All (AC-1-1 to AC-1-3) |
| US-2 | All (AC-2-1, AC-2-2) |
| US-3 | All (AC-3-1, AC-3-2) |
| US-4 | All (AC-4-1) |

---

## 2. Approach

- Add one function, `collect_and_build()`, that holds the collecting steps now written in the `collect` branch of `main()`, with the running check in front. Both `collect` and `view` call it.
- `view` calls it with standard output redirected to standard error, so its standard output stays one line.
- Not touched: `collect()`, `check_mod()`, `build()`, `build_index()`, the arguments of every command, the output text of `collect`.
- Risk: the running check is unverified on Windows, and where the game's user folder cannot be found `view` now ends with an error (both in ADR-0006, Consequences).

---

## 3. Scope of change (影響範囲)

- `src/aoe2_recap/cli.py`: add `collect_and_build()` after `build()` and before `main()`; change the `collect` and `view` branches of `main()`; add `import contextlib`.
- `tests/commands/test_cli.py`: add tests for QA02; fix `_game_running` in the `user` fixture.
- `README.md`, `README_ja.md`, `docs/architecture.md`, `docs_ja/architecture.md`: describe the new behaviour.

No new module and no new dependency.

---

## 4. Public interface

- `collect_and_build() -> bool`
    - Checks `_game_running()` first. If the game is running, prints `Not collecting: the game is running. Run again after the game ends` and returns `False`; it does not call `check_mod()`, moves no file and builds no report.
    - Otherwise calls `check_mod()`, `collect()`, and `build()` for each collected log, and returns `True`.
    - Prints to standard output. It takes no argument for the destination.
    - Exceptions: none caught. Exceptions and `SystemExit` from `check_mod()`, `collect()`, `build()` and `user_dir()` propagate as they do in `collect` today.
- `main()`, command `collect`: `if collect_and_build(): print(f'List: {build_index()} (open it with: aoe2-recap view)')`. While the game is running no list is built; the exit code is 0.
- `main()`, command `view` (arguments unchanged: `--no-open`): inside `contextlib.redirect_stdout(sys.stderr)` it calls `collect_and_build()` and `index = build_index()` (the list is rebuilt even while the game is running). Outside it, prints `index` to standard output and, unless `--no-open`, calls `webbrowser.open(index.as_uri())`.
- `collect()`, `check_mod()`, `build()`, `build_index()`: no change, and `collect()` does not check whether the game is running.

---

## 5. Considerations

- Error handling: a failure inside `collect_and_build()` stops `view` as it stops `collect` today; the list is not opened (ADR-0006 DP-05).
- Compatibility: the output text and destination of `collect` are unchanged. `view --no-open` still prints only the path on standard output (E01 AC-4-3).
- Safety: the game's folders are not written while the game is running (ADR-0005, ADR-0006).

---

## 6. Test policy (テストの方針)

All tests fix `_game_running` with `monkeypatch` so that the result does not depend on whether the game runs on the development machine: the `user` fixture sets it to `False`, and the running cases set it to `True`. Each docstring names the criterion (`QA02 AC-n-m`).

| AC | Method | Main points |
|---|---|---|
| AC-1-1 | unit | Replace `check_mod`, `collect`, `build`, `build_index` and `webbrowser.open` with recorders; the call order is as required. |
| AC-1-2 | unit | `view --no-open` moves the log into `logs/` and builds the report; `webbrowser.open` is not called; the parser rejects an option that skips collecting. |
| AC-1-3 | unit | With `capsys`, standard output of `view --no-open` is the one path line; `Collected:` and `No logs to collect` are on standard error. |
| AC-2-1 | unit | `collect` collects the log, builds the report and the list, and prints progress and the `List:` line to standard output; the existing `collect` tests still pass. |
| AC-2-2 | unit | Replace `collect_and_build`; both `collect` and `view` call it. |
| AC-3-1 | unit | Running: `collect` prints the notice to standard output; the profile log stays, `logs/` gains nothing, no report and no `index.html`. |
| AC-3-2 | unit | Running: `view` prints the notice to standard error, leaves the profile log, rebuilds the list and calls `webbrowser.open`; with `--no-open` standard output is the path only. |
| AC-4-1 | human | Read the four documents. No test. |

The existing `test_view_no_open_only_prints_the_path` (E01 AC-4-3) and `test_view_opens_the_list_in_the_browser` are expected to pass with only the `_game_running` fix; if not, find the reason before changing them.

---

## 8. Decisions

| Decision | Reference |
|---|---|
| Not collecting while the game is running; `collect` unchanged; progress of `view` on standard error; `--no-open` still collects; no new handling of a failure | `docs/ADR/ADR-0006_view-collects-first.md` |
| The tool writes only its own files in the game's folders | ADR-0005 |

---

## 9. Effect on lasting documents

| Document | Effect |
|---|---|
| `architecture.md` (map) | Changed: the description of `view` and `collect` follows the new behaviour and the running check (also `docs_ja/architecture.md`). |
| `README.md` (map) | Changed: the usage drops the `collect` step; the command table says `view` collects first (also `README_ja.md`). |
| Work item PRD | None: the PRD already states this behaviour. |
