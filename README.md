# aoe2-recap

Post-game reports for Age of Empires II: Definitive Edition. An XS script records where every unit and building was during a single-player game, and one command turns that record into an HTML page: a map you can scrub through in time, the battles, who killed whom, and how resources and armies grew.

日本語: [README_ja.md](README_ja.md)

[![A post-game report: map, battles, events, charts and tables](docs/images/report.png)](docs/images/report_full.png)

The whole game on one map, played back at any speed:

![The map of a whole game played back](docs/images/overview.gif)

Zoom in on a battle and watch it unit by unit:

![A battle seen up close](docs/images/battle.gif)

---

## Supported environment

| Item | Status |
| :--- | :--- |
| Game | Age of Empires II: Definitive Edition, Steam version. Verified with game version 101.103.57257 |
| macOS | Verified |
| Windows | Not verified. If it does not work, see [Windows in README_dev.md](README_dev.md#windows) and fix it |

## What you get

- A map of the game with a time slider and playback: units, buildings, territory, battles
- Each player's share of power at the time shown on the map, in seven measures (overall, territory, army, economy, military and civil production, offense), as bars or pie charts
- Lists of battles and events, charts of population, armies, kills and resources, and a breakdown of everything that was made and lost
- A list of all recorded games, folded by year, month and day, with the number of games won and lost. Games you do not want to see can be hidden
- Pages in English or Japanese, switched in the page
- Everything stays on your machine. Nothing is sent anywhere

## Limits

- Single-player games only (skirmish against the AI)
- The map must be chosen by name. A game whose map was picked with "Random" is not recorded (the game plays normally)
- Games played with the recorder do not count toward achievements, because the recorder is a data mod

---

## Install

You need the Steam version of the game and [uv](https://docs.astral.sh/uv/). Step-by-step guides:

- macOS: [setup_mac.md](setup_mac.md)
- Windows: [setup_windows.md](setup_windows.md)

In short:

```
uv tool install git+https://github.com/nemoto/aoe2-recap.git
aoe2-recap install
```

The first command installs the `aoe2-recap` command. The second places the recorder mod "A2LOG Recorder" in the game's local mods folder. Run `aoe2-recap install` again after every game update.

---

## How to play

1. Start the game. In Single Player → Skirmish, set **Data Mod** to **A2LOG Recorder** and choose a map by name.
2. Play. About 20 seconds into the game the chat shows `A2LOG: recording`.
3. After the game, look at the report:

   ```
   aoe2-recap view
   ```

   It first takes the new games out of the game folder and builds their reports, then opens the list of games in the browser.

Things to know:

- If the chat shows `A2LOG: NOT recording (map picked by Random)`, the map was picked with "Random" and this game is not recorded.
- The Data Mod setting sometimes goes back to the default after the game is restarted. Check it before starting a game.
- You can play several games and then run `view` once. It collects them all.
- While a game is in progress, nothing is collected. When the app is running and there are logs to collect, `view` takes 5 seconds to check whether a game is in progress. If one is, it says so and opens the list of the games collected so far. Run it again after the game has ended.
- In the list, click a year, month or day to open or close it (`▶` closed, `▽` open with something closed inside, `▼` all open). A closed year or month opens down to its newest day. "Open all" and "Close all" at the top work on the whole list, and an open year or month has a button that opens everything inside it. `Hide` takes a game out of the list, and "Show hidden games" brings the hidden ones back so that they can be shown again. The browser remembers the hidden games; nothing is deleted.
- In a report, the panel under the map shows each player's share of power at the time of the map; hover over a label or a part to see what it counts. The shares are estimates from the log (the notes at the foot of the report say how). Reports built by an earlier version show the panel after `aoe2-recap rebuild`.
- If a report cannot be built, one line says so (`Could not build the report of ...`). The reports of the other games are built, and the game that failed is tried again the next time you run `view`.
- Do not run `view` or `collect` while a game is paused or has stopped because the game window is in the background, or just after it starts (before `A2LOG: recording` appears in the chat). The rest of that game would not be recorded.
- For a game that should count toward achievements, set Data Mod back to the default.

## Reading the report

- Drag the slider or press Play to move through the game. The speed slider goes from 5× to 300×.
- Zoom the map with the wheel and drag to move. Double-click or press "Fit" to see the whole map again.
- Click a row under "Battles" or "Events" to jump to that place and time.
- Hover over a mark on the map to see what it is.
- The language menu is at the top right.

## Commands

| Command | What it does |
| :--- | :--- |
| `aoe2-recap install` | Place the recorder mod (again after every game update) |
| `aoe2-recap view` | Take the logs out of the game folder, one per game, build the reports, and open the list of games in the browser |
| `aoe2-recap collect` | The same collecting and building as `view`, without opening the browser. Use it to check that collecting works |
| `aoe2-recap rebuild` | Build all reports again from the collected logs |
| `aoe2-recap paths` | Print where the config, logs, reports and game folders are |
| `aoe2-recap uninstall` | Remove the recorder mod (quit the game first) |

## Settings

The config file is `~/.config/aoe2-recap/config.toml`. It is created on first run with every line commented out.

| Key | Meaning | Default |
| :--- | :--- | :--- |
| `lang` | Language the report pages open in (`"en"` or `"ja"`) | `"en"` |
| `min_listed_minutes` | Games shorter than this are left out of the list | `5` |
| `game_dir`, `users_dir` | Where the game is, when it is not in Steam's default place | |
| `data_dir` | Where logs and reports are kept | `~/.local/share/aoe2-recap` |

Your logs are never deleted by the tool, and reports can always be rebuilt from them.

---

## For developers

How it works, how to run it from source, how to add a language, and what to check on Windows: [README_dev.md](README_dev.md).

## License

MIT. See [LICENSE](LICENSE).

Age of Empires II: Definitive Edition is a trademark of Microsoft. This project is not affiliated with or endorsed by Microsoft.
