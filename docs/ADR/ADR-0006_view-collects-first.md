# ADR-0006: `view` collects new games first, and nothing is collected while the game is running

---

## 1. Context (コンテキスト)

After a game the user types two commands: `aoe2-recap collect` and then `aoe2-recap view` (BR-9 in `docs/BRD.md`). The aim is that `view` alone is enough.

`collect` runs `check_mod()`, then `collect()` (writes each game's log to `logs/`, moves the original file to `logs/raw/`, copies the replay), then `build()` for each collected game, then `build_index()`. `view` runs `build_index()`, prints the path of the list on standard output, and opens the list in the browser unless `--no-open` is given (`src/aoe2_recap/cli.py`).

If `view` collects, the user may run it during a game. `collect()` does not check whether the game is running today; only `uninstall` does (`_game_running()`). The game keeps appending to the log during a game, so moving the original file at that moment may split the record of that game. This has not been checked on a real machine.

---

## 2. Options (選択肢)

### DP-01: Collecting while the game is running
**Chosen: A**

#### Option A: Do not collect while the game is running
* **Overview:** `collect` prints that nothing was collected and ends. `view` prints the same, then rebuilds the list and opens it.
* **Pros:** ADR-0005 makes `uninstall` refuse to run while the game is running; collecting, which also changes the game's folder, gets the same protection.
* **Cons:** The user must run the command again after the game ends.

#### Option B: Protect `view` only
* **Not chosen:** `collect` would still move the file during a game, so the same problem stays reachable.

#### Option C: No protection
* **Not chosen:** It accepts a possible split record for a game with no way to recover it.

### DP-02: Role of the `collect` command
**Chosen: A**

#### Option A: Keep `collect` as it is
* **Overview:** `collect` collects, builds the reports of the collected games and rebuilds the list. `view` does what `collect` does now, then what `view` does now. Both use the same collecting code.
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

### DP-05: When collecting fails inside `view`
**Chosen: B**

#### Option A: Report, skip the failed game, and open the list
* **Not chosen:** The collecting part would behave differently from today.

#### Option B: Add no new handling
* **Overview:** The collecting part stays as it is, so a failure inside `view` stops in the same way as `collect` does today.
* **Pros:** The collecting part is unchanged.
* **Cons:** The list is not opened when collecting fails.

---

## 3. Decision (決定)

- [DP-01] Collecting while the game is running / 結果: 選択(A) / 根拠: Collecting moves a file the game is still writing, which may split the record of that game; as a precaution it is not done, like `uninstall` in ADR-0005.
- [DP-02] Role of the `collect` command / 結果: 選択(A) / 根拠: The collecting part stays as it is and `view` reuses it.
- [DP-03] Where `view` prints its progress / 結果: 選択(A) / 根拠: With one line on standard output, `view --no-open` still only prints the path (E01 AC-4-3).
- [DP-04] Collecting with `view --no-open` / 結果: 選択(A) / 根拠: `--no-open` only skips opening, so "view always collects" has no exception.
- [DP-05] When collecting fails inside `view` / 結果: 選択(B) / 根拠: The collecting part is not changed, so no new handling is added.

1. While the game is running, nothing is collected. `collect` prints that it did not collect and does nothing else. `view` prints that it did not collect, then rebuilds the list and opens it.
2. `collect` stays as it is: collect, build the reports of the collected games, rebuild the list. `view` does what `collect` does now, then what `view` does now. Both use the same collecting code. In `view` the list is rebuilt once, and the closing line of `collect` (`List: ... (open it with: aoe2-recap view)`) is not printed.
3. In `view`, progress of collecting goes to standard error and standard output stays one line, the path of the list. The `collect` command keeps printing to standard output.
4. `view --no-open` also collects. It skips only opening the list. No option skips collecting.
5. No new handling is added for a failure of collecting inside `view`. It stops in the same way as `collect` does today.

This adds one rule to the ownership rules of ADR-0005: collecting is not done while the game is running. It does not overturn ADR-0005.

---

## 5. Consequences (結果)

* **Positive:** The steps after a game become one command. The rule of not touching the game's folders while the game runs now covers collecting, not only `uninstall`.
* **Accepted costs:** Where the game's folder cannot be found, `view` used to open a past list; after this change it ends with an error. The running check (`_game_running`) is unverified on Windows, and a wrong "running" result skips collecting. `view --no-open` and `collect` become almost the same. Whether moving the log during a game really splits the record has not been checked on a real machine.
* **Affected parts:** `src/aoe2_recap/cli.py` (`main`, `collect`), `tests/commands/test_cli.py`, `README.md` and `README_ja.md`, `docs/architecture.md`, BR-9 in `docs/BRD.md` (its target of 2 commands is now met with 1; the BRD itself is not changed).
