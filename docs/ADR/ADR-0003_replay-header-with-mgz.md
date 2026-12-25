# ADR-0003: Take map and player information from the replay file, read with a pinned and patched mgz

---

## 1. Context

The log written by the XS script contains objects owned by players. It does not contain the terrain, the forests, the resources on the map, player names, civilizations, teams, colors, or the map that was played. All of these are in the header of the replay file (`.aoe2record`) that the game saves for every game. The replay body also records resignations, including that of the last player, which never reaches the XS log because the game ends at that moment.

The replay format is not documented and changes with game updates. The open-source library mgz parses it but lags behind the current save version.

---

## 2. Options

### Option A: Write everything from XS
* **Overview:** Have the script also write terrain, trees and player information.
* **Pros:** One source, no dependency on the replay format.
* **Cons:** XS cannot read player names or the terrain of every tile cheaply; tens of thousands of trees would bloat the log.

### Option B: Own replay parser
* **Overview:** Parse the header in this project.
* **Pros:** No dependency.
* **Cons:** The header is large and changes often; this would duplicate mgz.

### Option C: mgz, pinned to one version, with local patches
* **Overview:** Depend on `mgz==1.8.51`. Where the current save version differs from what that version expects, `reader.py` patches the parser's source at import time. If the patched parser fails, the unpatched one is tried.
* **Pros:** Little code. The patches are in one module. A pinned version cannot change under the patches.
* **Cons:** Patching source text is brittle; it is tied to exactly this mgz version. A game update can break reading until `reader.py` is updated.

---

## 3. Decision

Option C. Each game is stored as a pair: the log and its replay file, copied side by side at collection time. Because both are kept, a report can be rebuilt after `reader.py` has been fixed for a new save version.

The patches check that the source they replace is present and raise an error otherwise, so a different mgz version fails loudly.

---

## 5. Consequences

* **Positive:** The report shows terrain, forests, resources, names and civilizations without enlarging the log.
* **Accepted costs:** A log without its replay file cannot become a report. The dependency must stay pinned; upgrading mgz means reviewing the patches.
* **Affected parts:** `reader.py`, `analyze.py`, `cli.py` (`collect` pairs logs with replay files by map and start time), `pyproject.toml`.
