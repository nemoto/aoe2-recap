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
