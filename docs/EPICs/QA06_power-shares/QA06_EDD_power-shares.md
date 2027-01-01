# EDD: power-shares

QA06. The report of a game shows each player's share in seven measures of power at the time of the map. The values are worked out when the report is built; the page turns them into shares and draws them. Requirements are in `docs/EPICs/QA06_power-shares/QA06_PRD_power-shares.md`.

---

## 1. Requirements

| ID | Covered by this EDD |
|---|---|
| US-1 | All (AC-1-1 to AC-1-9) |
| US-2 | All (AC-2-1, AC-2-2) |
| US-3 | All (AC-3-1, AC-3-2) |

---

## 2. Approach

- A new module, `power.py`, works out the values that need the log: army, stock, gatherers, military production, civil production and offense, per player, every 30 seconds of game time and once more at the end of the game. `analyze()` calls it with what it has already read and puts the result in the report data as `power`.
- Territory stays in the page, which already counts it once a minute for its chart.
- The page turns values into shares, builds the overall measure and draws the panel as HTML (bars) or SVG (pie charts). The panel is drawn again only when the time step, the form or the language changes, so playback does not rewrite it on every frame.
- Unit costs come from `costs.json`, a file of the package made from the data of the aoe2techtree project: object number to food, wood, gold, stone.
- Not touched: the log format, `a2log.xs`, `logfile.py`, the list page, the summaries of the reports.

---

## 3. Scope of change (影響範囲)

- `src/aoe2_recap/power.py`: new.
- `src/aoe2_recap/costs.json`: new (data).
- `src/aoe2_recap/analyze.py`: collects the units it lists and calls `power.measure()`; the report data gains the key `power`.
- `src/aoe2_recap/report.html`: the panel, its styles and its script.
- `src/aoe2_recap/locales/en.json`, `ja.json`: the text of the panel and one note.
- `tests/unit/test_power.py`, `tests/unit/test_report_page.py`: new.
- `README.md`, `README_ja.md`, `docs/architecture.md`, `docs_ja/architecture.md`.

No new dependency of the package.

---

## 4. Public interface

No command, argument or output is changed. The report data (embedded in the page, not read by anything else) gains `power`.

`power.py`:

- `costs() -> {object number: (food, wood, gold, stone)}`: the table of `costs.json`.
- `times(duration) -> [ms]`: 0, 30 000, ... up to the duration, and the duration itself when it is not on a step.
- `capacity(stock, unit_costs) -> int`: how many of the units in `unit_costs` (one per building, each `(food, wood, gold, stone)`) can be paid from `stock`, cheapest first, each one taking its cost from the stock.
- `measure(units, buildings, plog, known, duration, names, defeated=None) -> dict`: `defeated` maps a player to the time of defeat; from then on the player's stock, and with it both kinds of production, count 0 (the log goes on writing the resources a defeated player had left). `units` are the log records of the units the report lists (`p`, `obj`, `cls`, `t0`, `gone`, `hp`, `tgt`, `objs`, `own`, `max`), `buildings` the building rows of the report, `plog` the player records, `known` the player numbers, `names` object number (text) to English name. Returns `{'step': 30000, 'army': {...}, 'stock': {...}, 'gather': {...}, 'mil': {...}, 'civ': {...}, 'offense': {...}}`; every measure maps a player number (text) to a list with one value per time of `times(duration)`.
    - army: AC-1-2. The cost is that of the unit's first object number the table knows (an upgrade keeps the cost of its line), 100 when none is known. Full hit points are the highest of the measured maximum and the hit points seen. A unit with no hit points left is not counted.
    - stock, gather: the two parts of AC-1-3.
    - mil, civ: AC-1-4, AC-1-5. A building counts from its completion to its removal.
    - offense: AC-1-6, from the counters of the player records.

The script of the report page (between the marks `// ---- power ----` and `// ---- end of power ----`):

- `powerAt(t) -> [{key, share, tip}]` for the keys `overall`, `terr`, `army`, `econ`, `mil`, `civ`, `offense`: `share` maps a player number to a share (0 to 1), or is `null` when the measure is 0 for all players; `tip` maps a player number to the text of the value behind the share.
- `powerHtml(rows, mode) -> HTML`: bars (`mode` `bar`) or pie charts (`pie`). Every part carries `data-tip` (player, percent, value).
- `drawPower(t)`: writes the panel when the time step, the form or the language has changed.
- The form is kept under `aoe2-recap-power` in local storage; any value but `bar` means pie charts.

---

## 5. Considerations

- Size: six measures, one number per player and 30 seconds: a 75-minute, 3-player game adds about 2 700 numbers, a few kilobytes.
- Time to build: every unit is looked at once per step of its life; a long game has a few thousand units and 150 steps.
- Old reports: the page of a report built earlier has neither the panel nor the data; `rebuild` makes both. The page draws no panel when the data has no `power`.
- The cost table ages with the game. A unit the table does not know counts 100, so a new unit is counted, only less exactly. The table is made again from the same source when it matters.
- Escaping: player names in the tips go through `esc()`.

---

## 6. Test policy (テストの方針)

`power.py` is tested with hand-made unit records, building rows and player records. The script of the panel is cut out of `report.html` between its two marks and run by Node.js with hand-made data (the whole page needs a canvas); without Node.js those tests are skipped.

| AC | Method | Main points |
|---|---|---|
| AC-1-1 | unit (page) | The territory share comes from the per-minute counts the page holds. |
| AC-1-2 | unit | Cost times 0.8 to 1.0 by hit points; unknown unit 100; villagers and fishing ships left out; a converted unit counts for the new owner; a unit gone or not yet there is not counted. |
| AC-1-3 | unit, unit (page) | Gatherers: job and target; idle, builder and repairer left out; fishing ship with a target. Stock is the sum of the four resources. The page takes the mean of the two shares, and one share alone when the other sum is 0. |
| AC-1-4 | unit | `capacity()`: four barracks and three militia's worth give 3; a hundred's worth give 4; cheapest first; no stock gives 0. A building counts from completion to removal. |
| AC-1-5 | unit | Town center, dock and market; worked out from the full stock, apart from military production. |
| AC-1-6 | unit | Kills and razings of the last 5 minutes; back to 0 after 5 quiet minutes. |
| AC-1-7 | unit (page) | The mean of the six shares; a measure that is 0 for all is left out and has a `null` share. |
| AC-1-8 | unit (page), human | Order of the measures; the value at a time step and at the end of the game; the tips. The place of the panel, following the slider and the hover: in a browser. |
| AC-1-9 | commands, human | A built report carries `power` and still refers to nothing outside itself. The size of a real report: by hand. |
| AC-2-1 | unit (page), human | Bars and pie charts from the same rows; an empty measure in both forms. The look: in a browser. |
| AC-2-2 | unit (page) | The kept form is read; a broken value means pie charts. |
| AC-3-1 | human | Reading the notes and the documents. |
| AC-3-2 | unit | The existing test that compares the keys of the language files. |

---

## 8. Decisions

None recorded as ADR; the choices made while writing the code are listed in the pull request.
