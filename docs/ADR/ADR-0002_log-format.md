# ADR-0002: The log is a sequence of 32-bit integers, one record per change, appended per game

---

## 1. Context

The XS script writes the log, and the Python tool reads it. XS can write integers, floats, strings and vectors to one file per map, whose name it cannot choose; the file persists across games on the same map. The size limit of the file is not documented, so the log has to stay small: a game has several hundred objects alive at once and lasts up to an hour or more.

The format is an interface between two programs that are updated separately (the mod in the game folder is rebuilt only when the player runs `install`), and logs are kept forever.

---

## 2. Options

### Option A: Text lines (CSV-like)
* **Overview:** One line per sample with all values as text.
* **Pros:** Readable without a tool.
* **Cons:** Several times larger. XS has weak string handling, and string writes carry length prefixes that make the file binary anyway.

### Option B: A full snapshot of all objects on every tick
* **Overview:** Every 3 seconds write every tracked object with all its values.
* **Pros:** Simple reader; any tick can be read on its own.
* **Cons:** Size grows with objects × ticks. Most objects (buildings, idle units) do not change between ticks.

### Option C: Integer records of changes
* **Overview:** Only 32-bit integers are written. The first integer of a record is `number * 16 + kind`; the kind fixes how many integers follow. A tick record carries the time. After it come records only for what changed: a new object, a position (when it moved at least half a tile, one tile for villagers and similar), hit points, target, object type, owner, maximum hit points, removal. Player values are written every fourth tick. A header record starts each game and carries the format version.
* **Pros:** Small. A reader can skip to the next record without understanding a kind's meaning, as long as it knows its length. Games in one file are separated by header records.
* **Cons:** Not readable without a tool. The state at a given time must be rebuilt by replaying the records.

---

## 3. Decision

Option C, with these rules:

1. A record kind keeps its number and its length forever. New information gets a new kind (up to 16 kinds fit).
2. The header carries a version number, raised when the meaning of the log changes.
3. The script always appends. The tool splits a file into games at header records when it collects.
4. A log that ends in the middle of a record is read up to the last complete record.

---

## 4. Comparison

| Aspect | A: text | B: snapshots | C: change records |
| :--- | :--- | :--- | :--- |
| Size for a long game | largest | large | about 1 MB for 75 minutes with 3 players |
| Reader complexity | low | low | medium (replay of changes) |
| Tolerates truncation | yes | yes | yes |
| Adding information later | new columns break old readers | same | new kind; old kinds unchanged |

---

## 5. Consequences

* **Positive:** Logs stay small enough for long games. Old logs stay readable by newer versions of the tool.
* **Accepted costs:** Inspecting a log needs `aoe2-recap dump`. Small movements below the threshold are not in the log.
* **Affected parts:** `a2log.xs` (writer), `logfile.py` (kinds and lengths), `analyze.py` (`read_log`).
