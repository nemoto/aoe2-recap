# ADR-0001: Record from inside the game with an XS script delivered as a local data mod

---

## 1. Context

The report needs the position, hit points and removal time of every unit and building over the whole game. The replay file holds only the orders given to units, so this information has to be taken from the running game.

The game offers XS scripts for user content. An XS script can read every unit by number (position, hit points, target, owner, class), read player values, and write integers to a file in the user's profile folder. The game loads an XS script in three ways: a custom random map script that names it with `#includeXS`, a scenario, or the file `Effects.xs` of a data mod.

The player wants to keep playing the game's standard maps in single-player skirmish.

---

## 2. Options

### Option A: Custom map scripts that include the XS script
* **Overview:** Ship copies of map scripts with `#includeXS a2log.xs` added. The player chooses these maps from the custom map list.
* **Pros:** Not a data mod, so the game's data is untouched.
* **Cons:** Only the shipped maps can be recorded. Each standard map needs its own copy, and the copies go stale when the game updates its maps. The custom map list is separate from the standard list the player normally uses.

### Option B: A local data mod whose `Effects.xs` carries the recording code
* **Overview:** `install` builds a mod in `mods/local/` that contains a copy of the game's `dat/` folder and the game's `Effects.xs` with `a2log.xs` appended. The recording rules are enabled from `EffectFunction2`, which the game calls at the start of every game. The player selects the mod with "Data Mod" in the game setup.
* **Pros:** Every standard map chosen by name is recorded. One setting in the game setup turns recording on and off. Nothing has to be maintained per map.
* **Cons:** Games with a data mod do not count toward achievements. The mod contains a copy of game files and must be rebuilt after every game update. The loading screen does not show the map and the players.

### Option C: Read the game's memory or hook the process
* **Overview:** An external program reads unit data from the running game.
* **Pros:** No limits from XS.
* **Cons:** Outside what the game allows for user content, fragile across updates, and different per platform. Excluded.

---

## 3. Decision

Option B. The goal is to record the games the player actually plays, which are on standard maps; Option A cannot do that without a copy per map. The cost of Option B, losing achievements in recorded games, is limited to the games in which the player turns the mod on.

`install` verifies that the game's `Effects.xs` still contains the line it hooks into and stops with a message when it does not, so a game update cannot produce a silently broken mod.

---

## 5. Consequences

* **Positive:** Recording is switched per game with one setting. The same code works for every standard map.
* **Accepted costs:**
    * Recorded games do not count toward achievements.
    * A game whose map was picked with "Random" is not recorded: the game derives the log file name from the selected map entry, and the "Random" entry yields no name, so the script cannot open its file. The script reports this in the chat (`A2LOG: NOT recording (map picked by Random)`).
    * `install` must be run again after every game update. `collect` detects the change and says so.
    * Multiplayer is out of scope, because all players would need the same data mod.
* **Affected parts:** `a2log.xs`, `cli.py` (`build_effects`, `install`, `uninstall`, `check_mod`), the setup guides.
