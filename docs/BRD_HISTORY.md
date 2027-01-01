# BRD history: aoe2-recap

> This file holds the details of each work item listed in section 9 of `docs/BRD.md`.
> New entries are appended at the end. Existing entries are not changed or removed; a change of state is appended as a `- 遷移:` line.

---

## 10. Requirements by work item

### QA02: `view` collects first

- **Business requirements**: BR-9 (its target of 2 commands is now met with 1)
- **Background**: After a game the player had to type two commands, `collect` and then `view`. Typing only `view` left the new game out of the list.
- **Changes**:
    - `view` collects the new games and builds their reports before it opens the list.
    - `collect` keeps doing what it did; both commands use the same collecting code.
    - Nothing is collected while the game is running.
- **Expected result**:
    - One command, `view`, takes the player from the end of a game to the report.
- 遷移: QA02 着手 2026-12-31 -- work started

### QF03: count a conquest as a defeat

- **Business requirements**: none changed
- **Background**: A game that ended with the last opponent conquered was listed as "No result recorded". Only resignations were counted as defeats.
- **Changes**:
    - A conquered player is counted as defeated. The signs are the chat line of the replay file that starts with the player mark, counted when the log does not show the player alive after it, and the alive flag of the log going from 1 to 0.
    - The rule for the result stays the same: lost when the player is defeated, won when every opponent is defeated.
- **Expected result**:
    - Games won by conquest are listed as won. Reports built earlier change after `aoe2-recap rebuild`.
- 遷移: QF03 着手 2027-01-01 -- work started

### QA04: fold the list of games by date

- **Business requirements**: none changed (BR-13 and BR-15 still hold: nothing is deleted, and the list opens from disk without a server)
- **Background**: The list showed one row per game and nothing else. With a few dozen games it was long, and games the player did not care about stayed in it.
- **Changes**:
    - The list is folded by year, month and day; the newest day is open when the list is opened. A closed group shows how many games it holds and how many were won and lost.
    - A game can be hidden and shown again. The browser remembers the hidden games; no file is changed.
- **Expected result**:
    - A long list opens as a few rows, and the player chooses which games are in it.
- 遷移: QA04 着手 2027-01-01 -- work started

### QF05: marks of the list that change direction

- **Business requirements**: none changed
- **Background**: In the list of games an open group was marked `▲` and a closed one `△`. The two differ only in their fill, so the state of a group was hard to see.
- **Changes**:
    - An open group is marked `▼` and a closed one `▶`, in front of the label. This replaces the marks named in the requirements of QA04 (AC-1-3).
- **Expected result**:
    - Whether a group is open shows at a glance.
- 遷移: QF05 着手 2027-01-01 -- work started
