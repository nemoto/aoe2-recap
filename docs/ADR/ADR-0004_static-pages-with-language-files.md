# ADR-0004: Reports are single static HTML files; data carries no display text and languages are files

---

## 1. Context

A report shows a map with a time slider, lists and charts for one game. Players read it on their own machine right after a game. It has to work on macOS and Windows without setup, and it should be readable in English and Japanese, with room for other languages. Unit, building, civilization and map names exist in the game's own string files for every language the game supports.

---

## 2. Options

### Topic 1: How a report is delivered

#### Option A: A local web server
* **Overview:** `view` starts a server that renders pages from the logs.
* **Pros:** Pages can be generated on demand.
* **Cons:** A process must keep running; a report cannot be opened from the file manager or sent to someone.

#### Option B: One static HTML file per game
* **Overview:** Building a report embeds its data as JSON into a template with inline CSS and JavaScript. A second page lists the games.
* **Pros:** Opens from disk, offline, on any OS. Can be copied or sent as one file.
* **Cons:** Changing the template requires rebuilding the reports (`rebuild`).

### Topic 2: Where the language is applied

#### Option A: At build time
* **Overview:** The report is built in one language; the data contains finished text.
* **Pros:** Simple pages.
* **Cons:** Switching language means rebuilding everything. Text is spread over Python and JavaScript.

#### Option B: In the page
* **Overview:** The report data contains no display text: names are keys (the English name, or `#<number>`), events are a kind plus arguments, results are codes. Every page embeds all language tables (`locales/<code>.json`) and, per language, the names of the keys it uses, taken from the game's string files. A menu in the page switches language; the choice is kept by the browser and passed along links.
* **Pros:** Switching is instant and needs no rebuild. A language is one JSON file; users can add one in their config folder. All text is in one place per language.
* **Cons:** Pages are somewhat larger. All rendering text must go through the lookup function.

---

## 3. Decision

Topic 1: Option B. Topic 2: Option B.

1. A report must outlive the session in which it was made and be openable without the tool; a static file does that.
2. Keeping display text out of the data makes the data independent of the reader's language and keeps the language files the only place to translate.

English is the default and the fallback for missing keys. Text recorded during the game (player names, AI names) is shown as recorded, whatever the page language.

Command output of `aoe2-recap` is English only.

---

## 4. Comparison

| Topic | Chosen | Main drawback of the other option |
| :--- | :--- | :--- |
| Delivery | Static file per game | A server must run to read a report |
| Language | Applied in the page from language files | A rebuild per language switch |

---

## 5. Consequences

* **Positive:** Reports are portable and offline. Adding a language needs no code change.
* **Accepted costs:** A change to the summary format requires `rebuild`; the list page leaves out summaries of an older format and says so.
* **Affected parts:** `report.html`, `index.html`, `i18n.js`, `i18n.py`, `locales/`, `names.py`, `analyze.py`, `cli.py` (`build`, `build_index`).
