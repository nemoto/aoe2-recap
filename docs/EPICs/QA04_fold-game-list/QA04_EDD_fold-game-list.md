# EDD: fold-game-list

QA04. The list of games is folded by year, month and day, and a game can be hidden. All of it is done in the list page; the command and the data it embeds are not changed. Requirements are in `docs/EPICs/QA04_fold-game-list/QA04_PRD_fold-game-list.md`.

---

## 1. Requirements

| ID | Covered by this EDD |
|---|---|
| US-1 | All (AC-1-1 to AC-1-6) |
| US-2 | All (AC-2-1 to AC-2-6) |
| US-3 | All (AC-3-1, AC-3-2) |

---

## 2. Approach

- The page keeps three pieces of state: the hidden games (`HIDDEN`, read from local storage when the page is loaded), whether hidden games are shown (`SHOW_HIDDEN`, off at first) and the open groups (`OPEN`: those kept for the tab in session storage when the newest game is the same, otherwise the groups of the newest game that is not hidden).
- `listRows()` turns the games and the state into the rows of the table; `render()` writes them as HTML. Every change of state (`toggleGroup()`, `hideGame()`, `showHidden()`) ends with `render()`, as the change of language already does.
- A group is named by a key: `2027`, `2027-01`, `2027-01-01`. The keys come from the `started` text of a game (`YYYY-MM-DD HH:MM`).
- One click handler on the table tells the hide button, a group cell and a game row apart.
- Not touched: `build_index()` and the rest of `cli.py`, the summaries of the reports, `report.html`, `i18n.js`.

---

## 3. Scope of change (影響範囲)

- `src/aoe2_recap/index.html`: the styles, the header (the switch) and the script.
- `src/aoe2_recap/locales/en.json`, `ja.json`: 14 keys added (`i_year`, `i_month`, `i_day`, `i_hide`, `i_unhide`, `i_show_hidden`, `i_games`, `i_games_one`, `i_count`, `i_count_sep`, `i_count_win`, `i_count_loss`, `i_count_none`, `i_foot_hidden`).
- `tests/unit/test_index_page.py`: new.
- `README.md`, `README_ja.md`, `docs/architecture.md`, `docs_ja/architecture.md`: describe the list.

No new module and no new dependency of the package. The tests of the page need Node.js on the development machine and are skipped without it.

---

## 4. Public interface

No command, argument, output or file format is changed. The functions below are the script of the list page.

- `readHidden() -> Set`: the page names kept under `HIDDEN_KEY` (`aoe2-recap-hidden`) in local storage. An empty set when nothing is kept, the value is not a JSON list, or local storage cannot be read; entries that are not text are dropped.
- `splitDate(game) -> [year, month, day, rest]`: the parts of `game.started`; `['?', '?', '?', started]` when it is not `YYYY-MM-DD ...`.
- `groupKeys(game) -> [yearKey, monthKey, dayKey]`.
- `openNewest(games, hidden) -> Set`: the keys of the first game that is not hidden; empty when there is none.
- `countGames(games) -> {n, win, loss, none}`: a result that is neither `win` nor `loss` counts as `none`.
- `textCount(count) -> text`: the count in the chosen language, from `i_count`, `i_games` (`i_games_one` for 1), `i_count_win`, `i_count_loss`, `i_count_none` and `i_count_sep`; parts that are 0 are left out.
- `listRows(games, hidden, showAll, open) -> rows`: `games` newest first. Games in `hidden` are left out unless `showAll`. A row is `{cells, game, hidden}` for a game or `{cells, game: null}` for a closed group. `cells` holds the year, month and day cells down to the closed group: `{key, label, open, count}` on the first row of a group, `null` after it. A group with no game to show yields no row.
- `render()`: writes the table, the line under it (`i_foot`, plus `i_foot_hidden` when a game is hidden) the number beside the switch, and the tick of the switch (from `SHOW_HIDDEN`; a browser may bring back an old tick without an event). A game row is `<tr class="game">` (`game hid` when hidden) with `data-href`; a group cell and the count of a closed group carry `data-key`; the hide button carries `data-page`.
- `readOpen(games, hidden) -> Set`: the keys kept under `OPEN_KEY` (`aoe2-recap-open`) in session storage, a JSON object `{newest, open}`, when `newest` is the page name of the first game and `open` is a list; otherwise `openNewest(games, hidden)`.
- `toggleGroup(key)`: opens a closed group, or closes an open one together with the groups inside it (keys that start with `key-`); writes `{newest, open}` to session storage (a failure is ignored); then `render()`. Local storage is not written.
- `hideGame(page, on)`: reads the kept names again (another tab may have changed them), adds or removes the page name, writes the set to local storage as a JSON list (a failure to write is ignored: the game is hidden until the page is loaded again), then `render()`.
- `showHidden(on)`: sets the switch, then `render()`.

---

## 5. Considerations

- Data kept by the browser: one key in local storage, a JSON list of page names, and one key in session storage for the open groups, which ends with the tab. A name that no longer matches a game stays in the list and has no effect. If the shape ever has to change, a new key can be used and the old one ignored; the loss is that games must be hidden again.
- A page opened from a file: browsers keep local storage for such pages; the tests do not cover this, so it is confirmed by hand.
- Cost: `listRows()` counts the games of a group when it meets the group, so a list of n games costs about n times the number of groups. A few thousand games stay well under a frame.
- Escaping: page names, labels and counts go through `esc()` before they are written as HTML, as the other values of the page do.
- The width of the date columns is set by the count under an open label; it stays on one line.

---

## 6. Test policy (テストの方針)

The script of a page built by `cli._page('index.html', games)` is run by Node.js with a stand-in for `document`, `localStorage`, `location` and `history`; the test reads the table the script wrote, as the text of each row. Without Node.js the tests are skipped.

| AC | Method | Main points |
|---|---|---|
| AC-1-1 | unit | The head row has the date columns in front; rows are newest first with labels on the first row of a group; a start that is not a date goes under `?`. |
| AC-1-2 | unit | Five games over three days: only the newest day is open, the older year is one row. An empty list gives the head row only. |
| AC-1-3 | unit (the click: human) | `toggleGroup()` on a closed year shows its months closed; on an open month it leaves one row. A year closed and opened again shows its months closed. The marks `▲` and `△`. |
| AC-1-4 | unit | A closed year, month and day each show the labels down to their level and the count at the end; counts with and without games that have no result; `1 game`; the count under an open label. Japanese text of the count. |
| AC-1-5 | unit | After `toggleGroup()` local storage is still empty and session storage holds the newest game and the open keys. A page loaded with kept keys opens those; with another newest game, or a broken value, the newest day. Setting the language and calling `render()` keeps a closed day closed. |
| AC-1-6 | unit (the click: human) | The game row carries `data-href` and a link, both with the language. |
| AC-2-1 | unit | After `hideGame()` the row is gone and the counts of its year, month and day are one less. |
| AC-2-2, AC-2-5 | unit | With both games of the newest day kept as hidden, the year is gone and the newest day that is left is open. |
| AC-2-3 | unit | `showHidden(true)`: the hidden game is back with class `hid` and the button `Show`, and is counted. Shown again, it is listed with the switch off. A tick set from outside is put back by `render()`. |
| AC-2-4 | unit | What `hideGame()` writes under `aoe2-recap-hidden`; a page loaded with a kept name hides that game; three broken values hide nothing; a name written after the page was loaded survives `hideGame()`. |
| AC-2-6 | unit | The line under the list and the number beside the switch, in English and Japanese. |
| AC-3-1 | human | Read the four documents. No test. |
| AC-3-2 | unit | The existing test that `en.json` and `ja.json` have the same keys (`tests/unit/test_i18n.py`). |

The clicks (AC-1-3, AC-1-6), the switch and the look are confirmed in a browser with the real list.

---

## 8. Decisions

| Decision | Reference |
|---|---|
| None recorded as an ADR: nothing here binds another work item. What was decided while writing is listed in the pull request. | - |

---

## 9. Effect on lasting documents

| Document | Effect |
|---|---|
| `architecture.md` (map) | Changed: the data section says where the hidden games are kept (also `docs_ja/architecture.md`). |
| `README.md` (map) | Changed: what the list does (also `README_ja.md`). |
| Work item PRD | None: the PRD already states this behaviour. |
