# What we learned about XS scripts and data mods

Findings from the macOS Steam version, game version v101.103.57257 (save version 68.9), December 2026. Nothing here is from official documentation; it is what was observed.

## XS

- The game executable exposes 233 XS functions. Useful ones: position (`xsGetUnitPosition`), hit points, target (`xsGetUnitTargetUnitId`), owner, object type, class (`xsGetUnitClass`), existence (`xsDoesUnitExist`), player attributes, and file output (`xsCreateFile` and the `xsWrite…` family).
- Good examples to read are the game's own `resources/_common/xs/ailib/GoalArrayOps.xs` and `Effects.xs`; constants are in `Constants.xs`.
- In a position vector, x and y are the map plane and z is the height.
- `xsGetUnitClass` returns the class plus 900 (a villager is 904).
- A killed unit disappears (`xsDoesUnitExist` becomes false). Its hit points go to 0 just before.
- A building under construction and the finished building have different numbers. They are at the same place, and the removal time of the first equals the appearance time of the second, so they can be joined.
- Objects of class 930 (flags) are created and removed in large numbers every few seconds (2808 in a 50-minute game). Together with 911 (miscellaneous) and 914 (terrain) they are best ignored in the script.
- Player attributes 326-333 are "units of this player killed by player N" (N = 1-8); 376-383 are the same for buildings.
- Unit numbers grow in the order of creation but can jump far: in one game 1156 was followed by 10718. Scanning only a small window ahead of the highest known number misses units.
- Global variables keep their values until the app is quit. When a second game starts in the same app session, the script still sees the values of the first one. Detecting that the game time went back is a workable way to reset.
- `infiniteLoopLimit = n;` inside a function limits its loops to n+1 iterations. `infiniteRecursionLimit = n;` stops all XS silently at the n-th call. No documented limit on work per rule execution was found.

## Log files

- `xsCreateFile` writes to `<user folder>/profile/<name>.xsdat`. The name cannot be chosen. For a custom map it is the map script's name; for a standard map played through a data mod it is the file name of the game's map script (for example `Highland.xsdat`).
- The file is kept across games; `xsCreateFile(true)` appends.
- `xsCreateFile` returns false when the map was picked with "Random". See [recording-random-maps.md](recording-random-maps.md).
- The often-quoted 1 MB size limit was not confirmed. Logs up to 0.8 MB were written without trouble.

## Loading an XS script

- A custom random map script loads a script with `#includeXS name.xs`; the script goes in `<user folder>/resources/_common/xs/`. Rules run without further steps.
- `Effects.xs` in `<user folder>/resources/_common/xs/` is not read.
- `Effects.xs` in a data mod is read for every game. Its rules start disabled. `EffectFunction2` (the Dark Age effect) is called once per player at the start of a game, and rules enabled there with `xsEnableRule` run. Resources added in `EffectFunction2` are overwritten by the starting resources.

## Local mods

- Anything placed in `mods/local/` that contains `dat` or `drs/gamedata_x2` is treated as a data mod: it shows with a gear in the mod manager, stays `Enabled: false` in `mod-status.json`, and takes effect only when selected as Data Mod in the game setup.
- A data mod without `resources/_common/dat/empires2_x2_p1.dat` cannot start a game (the error names a `.gpv` file).
- With a data mod selected, the loading screen does not show the map and the players, even when the whole `dat/` folder is copied. The cause is unknown.
- Games with a data mod do not count toward achievements; the game says so at the end.
- Standard map scripts placed in a mod (`resources/_common/drs/gamedata_x2/*.rms`, `*.rms2`) do not replace the game's scripts.
- The Data Mod setting sometimes returns to the default after the app is restarted. A replay made with the mod has the mod's name near the start of its header, which tells the two cases apart.

## Replay files

- The header is a raw deflate stream. mgz 1.8.51 needs two fixes for save version 68.9: one more string at the end of each player block (since save version 67), and a list where it skips 8 bytes (the list holds the names of XS scripts loaded by the map).
- In the decompressed header, the selected map number is at byte 116 and the actual map number at byte 120. For a map picked with "Random" the selected number is 137, which is not in `maps.json`.
- The last player's defeat is not seen by XS, because the game ends at that moment. Resignations are in the replay body as actions.

## Game settings file

- `profile/Player.nfp` is a raw deflate stream. The set of maps chosen for "Random" in the standard game follows the text `NONE:NONE:::false1` as a count and a list of 32-bit map numbers. The file is written at the start of a game and when the app quits, not when the selection is changed on screen.
