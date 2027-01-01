# Work item requirements (PRD)
**Work item:** QA04 Fold the list of games by date

---

## 1. Document information
| Item | Content |
| :--- | :--- |
| Related BRD | `docs/BRD.md` (BR-13, BR-15) |
| Decisions | None. The requirements below were given by the player; no decision in this work item binds another one |

---

## 2. Problem and purpose

### 2.1 Problem
The list of games (`index.html`) shows one row per game, newest first, and nothing else. With a few dozen games the list is long, the game the player looks for is hard to find, and games the player does not care about (tests, games left at once) stay in the way.

### 2.2 Goal and success indicators

| Indicator | Target | How it is measured |
| :--- | :--- | :--- |
| Rows shown when the list is opened | The games of the newest day, and one row for each older year | Open the list |
| Games the player does not want to see | Can be taken out of the list and brought back | Hide a game, show hidden games, show it again |

### 2.3 Target users
The same players as E01.

---

## 3. Scope

### 3.1 In scope
- The list page groups the games by year, month and day, and each group can be opened and closed
- A closed group shows how many games it holds and how many were won and lost
- A game can be hidden and shown again; hidden games are remembered by the browser
- `README.md`, `README_ja.md`, `docs/architecture.md` and `docs_ja/architecture.md` describe the list

### 3.2 Out of scope
- Deleting a report or a log
- Remembering which groups are open beyond the tab
- Sharing the hidden games between browsers or machines
- Sorting and filtering (by map, result, player)
- The report page of a game

---

## 4. User stories and requirements (要件)

| ID | User story | Priority |
| :--- | :--- | :--- |
| US-1 | As a player, I want the list folded by year, month and day with the newest day open, so that a long list stays short and I still see my latest games at once. | P0 |
| US-2 | As a player, I want to hide games I do not care about and bring them back when I want, so that the list shows only the games that matter to me. | P0 |
| US-3 | As a player, I want the documents to describe the list, so that I know how to use it. | P1 |

---

## 5. Details and acceptance criteria (受入)

### US-1: Fold by year, month and day
* **Summary:** The list has the columns year, month and day in front of the columns it had before (start, map, length, result, players). The start column holds the time of day. A year, a month and a day are groups; a label and a mark show each group on the first row of the group.
* **Acceptance criteria:**

| ID | Criterion | Judged by |
| :--- | :--- | :--- |
| AC-1-1 | Games are listed newest first under their year, month and day. The label of a group is on the first row of the group only. A game whose start is not a date is listed under a group labelled `?`. | machine |
| AC-1-2 | When the page is loaded, the year, month and day of the newest game that is not hidden are open and every other group is closed. A list without games is drawn without an error. | machine |
| AC-1-3 | A click on the label of a group, or on the count of a closed group, opens a closed group and closes an open one. An open group is marked `▲`, a closed one `△`. Opening a group does not open the groups inside it, and closing a group closes the groups inside it. | machine (the click itself: human) |
| AC-1-4 | A closed group takes one row: the labels down to its level (a closed month: year and month; a closed day: year, month and day; the labels above it only when the row is the first of those groups) and, at the right end, the count of the games in it, as `3 games (1 won, 2 lost)` (Japanese: `3戦 (1勝2敗)`). Games without a result are counted as a third part (`1 no result`, `1不明`); a part that is 0 is left out. An open group shows the same count under its label. | machine |
| AC-1-5 | Which groups are open is kept for the tab only (session storage, key `aoe2-recap-open`, with the page name of the newest game), so that coming back from a report finds the list as it was. A new tab or window is as in AC-1-2, and so is the same tab when the newest game of the list has changed or the kept value cannot be read. Changing the language keeps the open groups. | machine |
| AC-1-6 | A row of a game shows what it showed before and opens the report of that game when clicked (outside the year, month and day cells and the hide button). | machine (the click itself: human) |

### US-2: Hide games
* **Summary:** Each row of a game has a button that hides the game. A switch at the top of the page, off when the page is loaded, shows the hidden games too.
* **Acceptance criteria:**

| ID | Criterion | Judged by |
| :--- | :--- | :--- |
| AC-2-1 | A hidden game is not shown and is not counted in the counts of its groups. | machine |
| AC-2-2 | A group whose games are all hidden is not shown. | machine |
| AC-2-3 | With the switch on, hidden games are shown and counted, marked (dimmed), and their button shows them again. A game shown again is listed as before, with the switch off too. The tick of the switch always shows what the list does. | machine |
| AC-2-4 | The hidden games are kept by the browser (local storage, key `aoe2-recap-hidden`, a JSON list of the page names of the games), so they stay hidden when the page is loaded again and after `aoe2-recap rebuild`. A kept value that is not a list of names hides nothing. A game hidden in another tab of the same browser stays hidden when a game is hidden in this one. No file of the tool is written when a game is hidden. | machine |
| AC-2-5 | The groups open at first (AC-1-2) are those of the newest game that is not hidden. | machine |
| AC-2-6 | The line under the list gives the number of games shown and, when there are any, the number of hidden games; the switch carries the number of hidden games. | machine |

### US-3: Documents
* **Summary:** The READMEs and the architecture documents, in English and Japanese, describe the list.
* **Acceptance criteria:**

| ID | Criterion | Judged by |
| :--- | :--- | :--- |
| AC-3-1 | `README.md` and `README_ja.md` say that the list is folded by date and that games can be hidden; `docs/architecture.md` and `docs_ja/architecture.md` say where the hidden games are kept. | human |
| AC-3-2 | The text of the list is in the language files, and `en.json` and `ja.json` have the same keys. | machine |

---

## 6. Non-functional requirements
* **Safety:** Hiding a game changes nothing on disk: no log, report or list is written or deleted (BR-13).
* **Compatibility:** The summaries of the reports (`reports/*.json`) and the log format are not changed. No rebuild of the reports is needed; the list is rewritten by the next `view`, `collect` or `rebuild`.
* **Privacy:** Nothing is sent anywhere; the page still refers to nothing outside itself (E01 AC-4-1).

---

## 7. Success metrics
* All machine-judged acceptance criteria are covered by tests that pass.
* The human-judged parts (the clicks of AC-1-3 and AC-1-6, and AC-3-1) are confirmed in a browser and by reading the documents.

---

## Notes
* The hidden games belong to one browser on one machine. Another browser shows them all.
* A game is identified by the name of its report page, which holds the start time and the map.
