# Initial memo

The first written description of the idea, before anything was built. The tool ended up different in several points (a data mod instead of custom map scripts, a binary log instead of CSV lines, per-unit records instead of counts).

## Idea

For single-player skirmish in Age of Empires II: Definitive Edition, write an XS script and a custom random map script that record, at regular intervals during a game, how many units were lost and how resources and fighting developed.

## Environment and constraints

- macOS; the native version of the game, or the Windows version under CrossOver
- Only the game's own random map scripts (`.rms`) and XS scripts (`.xs`); no memory reading, no external hooks
- Output with `xsCreateFile` to a `.xsdat` file in the profile folder
    - Assume a file size limit of 1 MB: append a line every 5-10 seconds with a rule, not every frame
    - The file name cannot be chosen; it follows the map or scenario name
    - Use only the XS write functions (`xsWriteString`, `xsWriteInt`, `xsWriteFloat`, …)

## Wanted

1. An XS script that creates the log in `main`, enables a rule, and every 10 seconds writes per player: resources, unit and building counts, counts per category (villagers, military, town centers), the change since the last sample, and cumulative kills, losses and razed buildings.
2. A custom map script that wraps a standard map and loads the XS script.
3. Where to put the files on macOS, where the `.xsdat` appears, and what to watch for when reading it.

## Cautions

- XS looks like C but has no dynamic arrays and little string handling.
- Use only functions and constants that are known to exist.
