# Work item requirements (PRD)
**Work item:** QA06 Shares of power in the report of a game

---

## 1. Document information
| Item | Content |
| :--- | :--- |
| Related BRD | `docs/BRD.md` (BR-10, BR-12, BR-15) |
| Decisions | None. The requirements below were settled with the player; no decision in this work item binds another one |

---

## 2. Problem and purpose

### 2.1 Problem
The report of a game shows the map and, below it, one chart per value (territory, population, military, kills, resources). Who is ahead at a given moment has to be read from ten charts. There is no single view of how the players compare at the time shown on the map.

### 2.2 Goal and success indicators

| Indicator | Target | How it is measured |
| :--- | :--- | :--- |
| Who is ahead at the time shown on the map | Readable at a glance, in seven measures | Open a report and move the time slider |

### 2.3 Target users
The same players as E01.

---

## 3. Scope

### 3.1 In scope
- A panel between the map and the charts that shows each player's share in seven measures of power at the time of the map
- The panel drawn as horizontal bars stacked to 100% or as pie charts; the player switches between the two
- A table of unit costs shipped with the tool, used by two of the measures
- `README.md`, `README_ja.md`, `docs/architecture.md` and `docs_ja/architecture.md` describe the panel

### 3.2 Out of scope
- Changing the log format or the recording script. The resources a player has gathered in total, and the population limit, are not in the log and are not used
- Discounts and changes of cost by civilization and research
- Shares by team
- A chart of the shares over the whole game

---

## 4. User stories and requirements (要件)

| ID | User story | Priority |
| :--- | :--- | :--- |
| US-1 | As a player, I want to see each player's share of power in several measures at the time shown on the map, so that I see who was ahead and how that changed. | P0 |
| US-2 | As a player, I want to see the shares as bars or as pie charts, so that I can use the form I read best. | P1 |
| US-3 | As a player, I want the documents and the notes of the page to say what each measure counts, so that I can judge what the shares mean. | P1 |

---

## 5. Details and acceptance criteria (受入)

### US-1: Shares of power at the time of the map
* **Summary:** Seven measures, each a value per player at a moment of the game. The share of a player in a measure is the player's value divided by the sum of the values of all players. The values are worked out every 30 seconds of game time when the report is built (territory: every minute, as its chart).
* **Acceptance criteria:**

| ID | Criterion | Judged by |
| :--- | :--- | :--- |
| AC-1-1 | Territory: the number of tiles of a player's territory, the same value as the territory chart. | machine |
| AC-1-2 | Army: the sum, over the player's military units alive at that moment, of `cost x (0.8 + 0.2 x hit points / full hit points)`. cost is the sum of the food, wood, gold and stone the unit costs in the table shipped with the tool (100 for a unit the table does not know). Villagers, fishing ships and trade units are not military. A converted unit counts for its owner at that moment. Hit points move the value of a unit by 20% at most. | machine |
| AC-1-3 | Economy: the mean of two shares: the share of the resources in stock (food + wood + gold + stone) and the share of the civilian units gathering at that moment. Gathering: a villager whose present job is farming, woodcutting, mining gold or stone, foraging, herding, hunting or fishing, or a fishing ship, that has a target. An idle villager, a builder and a repairer do not count. When one of the two sums is 0 for all players, the other share alone is the share. | machine |
| AC-1-4 | Military production: the number of units the player could start at that moment: one for each finished, standing military production building (barracks, archery range, stable, siege workshop, castle, monastery, dock), while the resources in stock pay for the unit that stands for that building (militia, archer, scout cavalry, battering ram, a fixed 60 food and 60 gold for the castle, monk, galley). Buildings are served cheapest unit first, and every unit started takes its cost from the stock. Four barracks and resources for three militia give 3; resources for a hundred give 4; a building destroyed or an empty stock lowers the value at once. | machine |
| AC-1-5 | Civil production: the same for the town center (villager), the dock (fishing ship) and the market (trade cart). It is worked out from the full stock, apart from military production. | machine |
| AC-1-6 | Offense: the units killed plus the buildings razed by the player in the 5 minutes up to that moment (the values the game counts). A player who does nothing for 5 minutes is back at 0. | machine |
| AC-1-7 | Overall: the mean of the player's shares in the six measures above. A measure whose sum is 0 for all players is left out of the mean and is shown as an empty bar. | machine |
| AC-1-8 | The panel is between the map and the charts, shows the measures in the order overall, territory, army, economy, military production, civil production, offense, and follows the time of the map (slider, playback, a click on a chart or on a row of a list). A player's part has the player's color; hovering over it shows the player, the share in percent and the value behind it. | machine (the look and the hover: human) |
| AC-1-9 | A report is still one HTML file that loads nothing from the network, and the report of a 75-minute, 3-player game stays at 2 MB or less (BR-10, BR-15). Reports built earlier show the panel after `aoe2-recap rebuild`; until then they are as they were. | machine (the size: human) |

### US-2: Bars or pie charts
* **Summary:** A switch on the panel chooses the form.
* **Acceptance criteria:**

| ID | Criterion | Judged by |
| :--- | :--- | :--- |
| AC-2-1 | The panel shows one pie chart per measure, side by side, when the page is loaded. The switch changes the panel to horizontal bars stacked to 100%, one under the other, and back. Both forms show the same shares. | machine (the look: human) |
| AC-2-2 | The form chosen is kept by the browser (local storage, key `aoe2-recap-power`), so that the next report opens in the same form. A kept value that cannot be read means pie charts. | machine |

### US-3: Documents and notes
* **Acceptance criteria:**

| ID | Criterion | Judged by |
| :--- | :--- | :--- |
| AC-3-1 | The notes at the foot of the report say what each measure counts and what it leaves out. `README.md`, `README_ja.md`, `docs/architecture.md` and `docs_ja/architecture.md` describe the panel and name the source of the cost table. | human |
| AC-3-2 | The text of the panel is in the language files, and `en.json` and `ja.json` have the same keys. | machine |

---

## 6. Non-functional requirements
* **Safety and privacy:** The cost table is a file of the tool; nothing is fetched at run time (BR-12).
* **Compatibility:** The log format and the recording script are not changed. Logs of every version so far give the panel.
* **Size:** BR-10 holds (AC-1-9).

---

## 7. Success metrics
* All machine-judged acceptance criteria are covered by tests that pass.
* The human-judged parts are confirmed in a browser with the report of a real game and by reading the documents.

---

## Notes
* The measures are estimates from what the log holds. Economy counts gatherers, not the resources gathered, so the efficiency of a civilization and the walking distance do not show. Production does not know the population limit. Costs are the standard costs.
* The cost table is derived from the data of the aoe2techtree project (MIT license).
