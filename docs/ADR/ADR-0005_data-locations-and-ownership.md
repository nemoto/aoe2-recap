# ADR-0005: Keep settings and data in per-user folders, never delete logs, and touch only what the tool owns in the game's folders

---

## 1. Context

The tool is installed as a command with `uv tool install`, so there is no project folder to keep data in. It works inside two folders that belong to the game: the user folder (mods, profile, saved replays) and the installation (read only). A mistake there can damage the player's game settings or other mods.

The XS script keeps appending to one file per map in the profile folder. Logs are the only record of a game's unit data and cannot be recreated.

---

## 2. Options

### Option A: Keep everything next to the game files
* **Overview:** Leave logs in the profile folder and write reports beside them.
* **Pros:** Nothing to copy.
* **Cons:** The game's folder fills with files it does not know. Logs of many games pile up in one file per map.

### Option B: Per-user config and data folders
* **Overview:** Settings in `$XDG_CONFIG_HOME/aoe2-recap/` (default `~/.config/aoe2-recap/`), logs and reports in `$XDG_DATA_HOME/aoe2-recap/` (default `~/.local/share/aoe2-recap/`), on every OS. `collect` copies each game's log and replay file to `logs/`, then moves the original log file to `logs/raw/`.
* **Pros:** The game's profile folder is empty of logs after collecting. One place for everything the tool produces. The same paths on macOS and Windows.
* **Cons:** On Windows these are not the conventional application data folders.

---

## 3. Decision

Option B, with these ownership rules:

1. The game installation is only read.
2. In the game's user folder the tool writes only `mods/local/A2LOG Recorder/`. `uninstall` removes that folder and the mod's own entry in `mods/mod-status.json`, after saving a copy of that file to the data folder. It refuses to run while the game is running.
3. `collect` handles only `.xsdat` files that start with this tool's header record. Other files in the profile folder are left alone.
4. The tool never deletes a log. Originals go to `logs/raw/`; collected games already present are skipped.
5. Reports and the list are derived data and may be overwritten at any time.
6. The tool makes no network connection at run time.

---

## 5. Consequences

* **Positive:** Removing the tool leaves the game as it was. Losing or changing reports never loses data.
* **Accepted costs:** `logs/raw/` grows and is cleaned only by hand. The replay file is copied, so it exists twice.
* **Affected parts:** `paths.py`, `cli.py` (`collect`, `install`, `uninstall`), the setup guides.
