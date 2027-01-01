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

### QF05: marks of the list that change direction, and opening all

- **Business requirements**: none changed
- **Background**: In the list of games an open group was marked `▲` and a closed one `△`. The two differ only in their fill, so the state of a group was hard to see. An older game took three clicks to reach (year, month, day), and there was no way to open or close everything at once.
- **Changes**:
    - The mark is in front of the label: `▶` for a closed group, `▽` for an open group with a closed group inside it, `▼` for an open group with everything inside it open. This replaces the marks named in the requirements of QA04 (AC-1-3).
    - An open year or month has a small button: "Open all inside" opens every group inside it, and "Close inside" closes them and leaves the group open.
    - Two buttons at the top of the page open and close every group of the list.
    - A click on a closed year or month opens it down to its newest day: a year opens with its newest month and that month's newest day open, a month with its newest day open. The other groups inside stay closed.
    - The columns have fixed widths, so that opening and closing a group does not move them.
    - What these buttons open and close is kept for the tab like a click on a label (QA04 AC-1-5).
- **Expected result**:
    - Whether a group is open shows at a glance, and a whole year or the whole list opens with one click.
- 遷移: QF05 着手 2027-01-01 -- work started

### QA06: shares of power in the report of a game

- **Business requirements**: none changed (BR-10, BR-12 and BR-15 still hold: the size of a report, no network at run time, one file that opens from disk)
- **Background**: Who was ahead at a moment of a game had to be read from ten charts. There was no single view of how the players compare at the time shown on the map.
- **Changes**:
    - A panel between the map and the charts shows each player's share in seven measures at the time of the map: overall, territory, army, economy, military production, civil production, offense.
    - The panel is drawn as bars stacked to 100% or as pie charts.
    - A table of unit costs is shipped with the tool. The log format and the recording script are not changed.
- **Expected result**:
    - Who is ahead, and in what, shows at a glance while the game is played back.
- 遷移: QA06 着手 2027-01-01 -- work started
