# Recording a game whose map was picked with "Random"

A write-up for engineers of what was tried. The outcome: it is not possible without giving up a normal feature of the game, so such games are not recorded.

## The problem

In the game setup the player can choose "Random" as the map and mark a set of maps to draw from. With the recorder mod selected, such a game starts and plays normally, but no log appears.

The script runs to the end. `xsCreateFile` returns false. The game builds the log file name from the selected map entry; the "Random" entry (number 137, absent from `maps.json`) gives no name, so the file cannot be opened. `xsCreateFile` takes no file name, so the script has no way around it.

Two earlier guesses turned out wrong. "Maps with many objects stop the script" did not hold: a map that failed had fewer objects than one that worked. "The second game in one app session fails" did not hold either: the failing games were simply the ones where "Random" had been used. The changes made for those guesses (scanning the initial objects over several calls, resetting when the game time goes back) do no harm and were kept; the second one is needed anyway.

## What was tried

### 1. A custom map that draws the map itself

A custom random map script that picks one of several standard maps with `start_random` / `percent_chance` and loads it with `#include_drs`. A small XS file loaded with `#includeXS` wrote which map was drawn into the log.

This worked: games were recorded and the report showed the real map name. But the game does not let the player select a custom map while the standard map list has any map marked for "Random". As long as the custom map stays selected, it can be played. Once another map is chosen, the custom map cannot be chosen again until the "Random" marks are reset. Using this would cost the player their normal "Random" setup, so it was dropped.

### 2. An extra entry in the map table of the data mod

Adding an entry to the mod's `dat/maps.json`: the entry does not appear in the map list.

### 3. A row for "Random" in the map table

Adding a row for number 137 to the mod's `dat/maps.json`: `xsCreateFile` still returns false.

### 4. Replacing one standard map

Putting a replacement for one standard map script (`resources/_common/drs/gamedata_x2/hamburger.rms2`) in the data mod, or in a second mod: the game keeps using its own script. A mod with `drs/gamedata_x2` is itself treated as a data mod.

### 5. Choosing the set of maps outside the game

A page that let the player choose the maps to draw from, for use with the custom map of attempt 1. It only works if the game's own "Random" marks are cleared, which is the same cost as in attempt 1.

## Where it stands

- A game whose map was picked with "Random" is not recorded. The script says `A2LOG: NOT recording (map picked by Random)` in the chat.
- To record a game, choose the map by name.
- To check whether a game update has changed this: select the mod, set the map to "Random", start a game. If the chat says `A2LOG: recording`, it works now.
