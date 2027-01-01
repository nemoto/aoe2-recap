"""The list page (index.html) run outside a browser.

The script of the built page is run by Node.js with a small stand-in for the browser (document, localStorage,
location, history). The tests are skipped where Node.js is not installed.
"""

import json
import shutil
import subprocess

import pytest

from aoe2_recap import cli

NODE = shutil.which('node')
pytestmark = pytest.mark.skipif(NODE is None, reason='Node.js is not installed')

RUNNER = r"""
const fs = require('fs'), vm = require('vm');
const [page, lang, storage, session, expr] = process.argv.slice(2);
const html = fs.readFileSync(page, 'utf8');
const src = html.slice(html.indexOf('<script>') + 8, html.lastIndexOf('</script>'));
const els = {};
globalThis.document = {
  title: '', documentElement: { lang: '' }, querySelectorAll: () => [],
  getElementById: id => els[id] ??= { id, innerHTML: '', textContent: '', value: '', checked: false, dataset: {} },
};
const store = data => ({ data, getItem(k) { return k in this.data ? this.data[k] : null; }, setItem(k, v) { this.data[k] = String(v); } });
globalThis.localStorage = store(JSON.parse(storage));
globalThis.sessionStorage = store(JSON.parse(session));
globalThis.location = { hash: '#lang=' + lang, href: '' };
globalThis.history = { replaceState() {} };
globalThis.TABLE = () => els.games.innerHTML;
// The text of each row, cells joined by '|', so that a test reads like the page (without the open-all buttons of the groups)
globalThis.ROWS = () => els.games.innerHTML.replace(/<button class="in"[^>]*>[^<]*<\/button>/g, '').split('</tr>').filter(Boolean).map(r =>
  r.split(/<\/t[dh]>/).slice(0, -1).map(c => c.replace(/<br>|<\/div>|<div[^>]*>/g, ' ').replace(/<[^>]*>/g, '').replace(/\s+/g, ' ').trim()).join('|'));
vm.runInThisContext(src);
console.log(JSON.stringify(vm.runInThisContext(expr)));
"""


def _game(started, result='win', map_name='Coastal'):
    stamp = started.replace('-', '').replace(' ', '-').replace(':', '') + '00'
    players = [dict(name='nemo', color='#3b82f6', civ='Huns', alive=True, kills=1, lost=2, razings=3, razed=4)]
    return dict(started=started, map=map_name, duration=600000, result=result, players=players, names={'en': {}},
                page=f'{stamp}_{map_name}.html', format=2)


# Newest first, as build_index() hands them to the page
GAMES = [_game('2027-01-01 12:14', 'win'), _game('2027-01-01 10:00', 'loss', 'Baltic'), _game('2026-12-31 23:15', 'none'),
         _game('2026-12-30 14:50', 'win'), _game('2026-11-02 09:00', 'loss')]
NEWEST, SECOND, EVE = GAMES[0]['page'], GAMES[1]['page'], GAMES[2]['page']


@pytest.fixture
def page(tmp_path):
    """Run an expression in the built list page: page(expr, games, lang, storage, session). Returns its value.

    storage is what the browser keeps (local storage), session what it keeps for the tab (session storage).
    """
    runner = tmp_path / 'runner.js'
    runner.write_text(RUNNER, encoding='utf-8')

    def run(expr, games=GAMES, lang='en', storage=None, session=None):
        html = tmp_path / 'index.html'
        html.write_text(cli._page('index.html', games), encoding='utf-8')
        got = subprocess.run([NODE, str(runner), str(html), lang, json.dumps(storage or {}), json.dumps(session or {}), expr],
                             capture_output=True, text=True, encoding='utf-8')
        assert got.returncode == 0, got.stderr
        return json.loads(got.stdout)

    return run


def test_list_has_the_date_columns_in_front_of_the_present_ones(page):
    """QA04 AC-1-1: year, month, day, then the columns the list had before."""
    rows = page('ROWS()')

    assert rows[0] == ('Year|Month|Day|Started|Map|Length|Result|'
                       'Player (civilization) units killed / lost · buildings destroyed / lost|')


def test_list_opens_only_the_newest_day_at_first(page):
    """QA04 AC-1-1, AC-1-2, AC-1-4: the newest day is open, the other groups are one closed row each, newest first."""
    rows = page('ROWS()')

    assert rows[1:] == [
        '▼ 2027 2 games (1 won, 1 lost)|▼ 01 2 games (1 won, 1 lost)|▼ 01 2 games (1 won, 1 lost)|12:14|Coastal|10:00|Won|nemo (Huns) 1 / 2 · 3 / 4|Hide',
        '|||10:00|Baltic|10:00|Lost|nemo (Huns) 1 / 2 · 3 / 4|Hide',
        '▶\ufe0e 2026|3 games (1 won, 1 lost, 1 no result)',
    ]


def test_closed_rows_show_the_date_down_to_their_level_and_the_count(page):
    """QA04 AC-1-3, AC-1-4: a closed month shows year and month, a closed day year, month and day, the count at the end."""
    rows = page("toggleGroup('2026'), toggleGroup('2026-12-31'), ROWS()")

    assert rows[3:] == [
        '▽ 2026 3 games (1 won, 1 lost, 1 no result)|▽ 12 2 games (1 won, 1 no result)|▶\ufe0e 31|1 game (1 no result)',
        '||▶\ufe0e 30|1 game (1 won)',
        '|▶\ufe0e 11|1 game (1 lost)',
    ]


def test_a_click_on_an_open_group_closes_it(page):
    """QA04 AC-1-3: the newest month closed: its row shows year and month, and the days under it are gone."""
    rows = page("toggleGroup('2027-01'), ROWS()")

    assert rows[1:] == ['▽ 2027 2 games (1 won, 1 lost)|▶\ufe0e 01|2 games (1 won, 1 lost)', '▶\ufe0e 2026|3 games (1 won, 1 lost, 1 no result)']


def test_the_mark_of_a_group_points_down_when_open_and_right_when_closed(page):
    """QF05: the mark is in front of the label and changes its direction, not only its fill."""
    table = page('TABLE()')

    assert '<td class="grp" data-key="2027">▼ 2027<div' in table and '<td class="grp" data-key="2026">▶\ufe0e 2026</td>' in table
    assert '▲' not in table and '△' not in table
    assert '▶\ufe0e' in table and table.count('▶') == table.count('▶\ufe0e')  # never the emoji form


def test_closing_a_group_closes_the_groups_inside_it(page):
    """QA04 AC-1-3: what was opened inside a year is closed with it: opened again, only its newest day is open."""
    rows = page("toggleGroup('2026'), toggleGroup('2026-12-30'), toggleGroup('2026'), toggleGroup('2026'), ROWS()")

    assert [r.split('|')[:3] for r in rows[3:]] == [
        ['▽ 2026 3 games (1 won, 1 lost, 1 no result)', '▽ 12 2 games (1 won, 1 no result)', '▼ 31 1 game (1 no result)'],
        ['', '', '▶\ufe0e 30'], ['', '▶\ufe0e 11', '1 game (1 lost)']]


def test_opening_a_year_opens_its_newest_month_and_day(page):
    """QF05: a closed year opens down to its newest day; its other months and days stay closed."""
    rows = page("toggleGroup('2026'), ROWS()")

    assert rows[3:] == [
        '▽ 2026 3 games (1 won, 1 lost, 1 no result)|▽ 12 2 games (1 won, 1 no result)|▼ 31 1 game (1 no result)'
        '|23:15|Coastal|10:00|No result recorded|nemo (Huns) 1 / 2 · 3 / 4|Hide',
        '||▶\ufe0e 30|1 game (1 won)',
        '|▶\ufe0e 11|1 game (1 lost)',
    ]


def test_opening_a_month_opens_its_newest_day(page):
    """QF05: a closed month opens with its newest day open."""
    rows = page("toggleGroup('2027-01'), toggleGroup('2027-01'), ROWS()")

    assert rows[1].startswith('▼ 2027 2 games (1 won, 1 lost)|▼ 01 2 games (1 won, 1 lost)|▼ 01 2 games (1 won, 1 lost)|12:14|')


def test_opening_a_group_goes_to_the_newest_game_that_is_shown(page):
    """QF05: a hidden game does not decide which day opens, unless hidden games are shown."""
    rows, with_hidden = page(f"hideGame('{EVE}', true), [(toggleGroup('2026'), ROWS()), (toggleGroup('2026'), showHidden(true), toggleGroup('2026'), ROWS())]")

    assert rows[3].split('|')[2] == '▼ 30 1 game (1 won)'
    assert [r.split('|')[2] for r in with_hidden[3:5]] == ['▼ 31 1 game (1 no result)', '▶\ufe0e 30']


def test_open_groups_are_kept_for_the_tab_only(page):
    """QA04 AC-1-5: the open groups go to the storage of the tab with the newest game, and nothing is kept for later visits."""
    kept, session = page("toggleGroup('2026'), toggleGroup('2027'), [localStorage.data, sessionStorage.data]")

    assert kept == {}
    assert json.loads(session['aoe2-recap-open']) == {'newest': NEWEST, 'open': ['2026', '2026-12', '2026-12-31']}


def test_coming_back_in_the_same_tab_finds_the_groups_as_they_were(page):
    """QA04 AC-1-5: a page loaded with the groups kept for the tab opens those, not the newest day."""
    rows = page('ROWS()', session={'aoe2-recap-open': json.dumps({'newest': NEWEST, 'open': ['2026', '2026-11']})})

    assert rows[1:] == ['▶\ufe0e 2027|2 games (1 won, 1 lost)', '▽ 2026 3 games (1 won, 1 lost, 1 no result)|▶\ufe0e 12|2 games (1 won, 1 no result)',
                        '|▽ 11 1 game (1 lost)|▶\ufe0e 02|1 game (1 lost)']


@pytest.mark.parametrize('kept', [json.dumps({'newest': 'older.html', 'open': ['2026']}), 'not json', '[]', json.dumps({'newest': NEWEST})])
def test_groups_kept_for_another_list_or_broken_are_not_used(page, kept):
    """QA04 AC-1-5: when the newest game has changed, or the kept value is broken, the newest day is open."""
    rows = page('ROWS()', session={'aoe2-recap-open': kept})

    assert rows[1].startswith('▼ 2027 2 games (1 won, 1 lost)|▼ 01') and rows[3] == '▶\ufe0e 2026|3 games (1 won, 1 lost, 1 no result)'


def test_changing_the_language_keeps_the_open_groups(page):
    """QA04 AC-1-5: the list is drawn again in the other language with the same groups open."""
    rows = page("toggleGroup('2027-01-01'), LANG = 'ja', render(), ROWS()", lang='en')

    assert rows[1:] == ['▽ 2027 2戦 (1勝1敗)|▽ 01 2戦 (1勝1敗)|▶\ufe0e 01|2戦 (1勝1敗)', '▶\ufe0e 2026|3戦 (1勝1敗1不明)']


def test_a_game_row_links_to_its_report(page):
    """QA04 AC-1-6: a game row still opens the report of that game in the chosen language."""
    table = page('TABLE()', lang='ja')

    assert f'data-href="{NEWEST}#lang=ja"' in table and f'<a href="{NEWEST}#lang=ja">12:14</a>' in table


def test_a_hidden_game_leaves_the_list_and_the_counts(page):
    """QA04 AC-2-1: the hidden game is not shown and is not counted."""
    rows = page(f"hideGame('{SECOND}', true), ROWS()")

    assert rows[1:3] == [
        '▼ 2027 1 game (1 won)|▼ 01 1 game (1 won)|▼ 01 1 game (1 won)|12:14|Coastal|10:00|Won|nemo (Huns) 1 / 2 · 3 / 4|Hide',
        '▶\ufe0e 2026|3 games (1 won, 1 lost, 1 no result)',
    ]


def test_a_group_with_only_hidden_games_is_not_shown(page):
    """QA04 AC-2-2, AC-2-5: the year 2027 is gone, and the newest day that is left is the one open at first."""
    rows = page('ROWS()', storage={'aoe2-recap-hidden': json.dumps([NEWEST, SECOND])})

    assert rows[1:] == [
        '▽ 2026 3 games (1 won, 1 lost, 1 no result)|▽ 12 2 games (1 won, 1 no result)|▼ 31 1 game (1 no result)'
        '|23:15|Coastal|10:00|No result recorded|nemo (Huns) 1 / 2 · 3 / 4|Hide',
        '||▶\ufe0e 30|1 game (1 won)',
        '|▶\ufe0e 11|1 game (1 lost)',
    ]


def test_show_hidden_brings_the_hidden_games_back_marked_and_counted(page):
    """QA04 AC-2-3: with the switch on, a hidden game is shown, marked, counted, and can be shown again."""
    rows, table = page(f"hideGame('{SECOND}', true), showHidden(true), [ROWS(), TABLE()]")

    assert rows[1:3] == [
        '▼ 2027 2 games (1 won, 1 lost)|▼ 01 2 games (1 won, 1 lost)|▼ 01 2 games (1 won, 1 lost)|12:14|Coastal|10:00|Won|nemo (Huns) 1 / 2 · 3 / 4|Hide',
        '|||10:00|Baltic|10:00|Lost|nemo (Huns) 1 / 2 · 3 / 4|Show',
    ]
    assert f'<tr class="game hid" data-href="{SECOND}#lang=en">' in table


def test_showing_a_hidden_game_again_puts_it_back(page):
    """QA04 AC-2-3: after the game is shown again the list is as it was, with the switch off too."""
    rows = page(f"hideGame('{SECOND}', true), showHidden(true), hideGame('{SECOND}', false), showHidden(false), ROWS()")

    assert rows[2] == '|||10:00|Baltic|10:00|Lost|nemo (Huns) 1 / 2 · 3 / 4|Hide'


def test_hidden_games_are_kept_by_the_browser(page):
    """QA04 AC-2-4: hiding writes the page names under one key; showing again takes the name out."""
    kept = page(f"hideGame('{SECOND}', true), hideGame('{EVE}', true), hideGame('{SECOND}', false), localStorage.data")

    assert kept == {'aoe2-recap-hidden': json.dumps([EVE])}


def test_hiding_keeps_the_games_hidden_in_another_tab(page):
    """QA04 AC-2-4: a name written by another tab after this page was loaded is not lost."""
    kept = page(f"localStorage.data['aoe2-recap-hidden'] = JSON.stringify(['{EVE}']), hideGame('{SECOND}', true), localStorage.data")

    assert json.loads(kept['aoe2-recap-hidden']) == [EVE, SECOND]


def test_the_switch_shows_what_the_list_does(page):
    """QA04 AC-2-3: the tick follows the state of the list, also when the browser brought back an old tick."""
    ticks = page("[document.getElementById('show-hidden').checked = true, render(), document.getElementById('show-hidden').checked, "
                 "showHidden(true), document.getElementById('show-hidden').checked]")

    assert [ticks[2], ticks[4]] == [False, True]


def test_hidden_games_kept_by_the_browser_are_hidden_at_the_next_visit(page):
    """QA04 AC-2-4: a page opened with a kept name starts with that game hidden; the switch starts off."""
    rows, foot = page("[ROWS(), document.getElementById('foot').textContent]", storage={'aoe2-recap-hidden': json.dumps([SECOND])})

    assert rows[1].startswith('▼ 2027 1 game (1 won)|') and len(rows) == 3
    assert foot == 'Click a row to open the report of that game. 4 games. 1 hidden.'


@pytest.mark.parametrize('kept', ['not json', '{"a":1}', '[1,null]'])
def test_a_broken_kept_value_hides_nothing(page, kept):
    """QA04 AC-2-4: a value that is not a list of names is read as no hidden game."""
    rows = page('ROWS()', storage={'aoe2-recap-hidden': kept})

    assert len(rows) == 4


def test_the_foot_and_the_switch_tell_how_many_games_are_hidden(page):
    """QA04 AC-2-6: the foot counts the games shown and the hidden ones; the switch carries the number too."""
    foot, label = page(f"hideGame('{SECOND}', true), [document.getElementById('foot').textContent, "
                       "document.getElementById('hidden-count').textContent]", lang='ja')

    assert foot == '行を押すとその対戦のレポートを開く。4 対戦。非表示 1 対戦。'
    assert label == '(1)'


def test_an_empty_list_is_drawn_without_an_error(page):
    """QA04 AC-1-2: no game, no group to open."""
    assert page('ROWS()', games=[]) == ['Year|Month|Day|Started|Map|Length|Result|Player (civilization) units killed / lost · buildings destroyed / lost|']


def test_a_game_without_a_date_is_listed_under_a_group_of_its_own(page):
    """QA04 AC-1-1: a start that is not a date does not break the list."""
    rows = page('ROWS()', games=[_game('2027-01-01 12:14') | {'started': 'unpaired'}])

    assert rows[1].startswith('▼ ? 1 game (1 won)|▼ ? 1 game (1 won)|▼ ? 1 game (1 won)|unpaired|Coastal|')


def test_an_open_group_with_a_closed_group_inside_has_a_hollow_mark(page):
    """QF05: hollow while something inside is closed, filled when all inside is open; an open day is always filled."""
    rows = page("toggleGroup('2026'), toggleGroup('2026-12'), toggleGroup('2026-11'), ROWS()")

    assert rows[3].startswith('▽ 2026 3 games (1 won, 1 lost, 1 no result)|▶\ufe0e 12|')
    assert rows[4].startswith('|▼ 11 1 game (1 lost)|▼ 02 1 game (1 lost)|09:00|')


def test_open_inside_opens_every_group_of_one_group(page):
    """QF05: the button of an open year opens its months and days; the other years stay as they are."""
    rows, table = page("toggleGroup('2027'), toggleGroup('2026'), openInside('2026'), [ROWS(), TABLE()]")

    assert [r.split('|')[:4] for r in rows[1:]] == [
        ['▶\ufe0e 2027', '2 games (1 won, 1 lost)'],
        ['▼ 2026 3 games (1 won, 1 lost, 1 no result)', '▼ 12 2 games (1 won, 1 no result)', '▼ 31 1 game (1 no result)', '23:15'],
        ['', '', '▼ 30 1 game (1 won)', '14:50'],
        ['', '▼ 11 1 game (1 lost)', '▼ 02 1 game (1 lost)', '09:00'],
    ]
    assert '<button class="in" data-fold="2026">Close inside</button>' in table


def test_open_inside_opens_a_closed_group_too(page):
    """QF05: called for a closed group, it opens the group and all inside it."""
    rows = page("openInside('2026-12'), toggleGroup('2026'), ROWS()")

    assert [r.split('|')[:3] for r in rows[3:]] == [['▽ 2026 3 games (1 won, 1 lost, 1 no result)', '▼ 12 2 games (1 won, 1 no result)', '▼ 31 1 game (1 no result)'],
                                                    ['', '', '▼ 30 1 game (1 won)'], ['', '▶\ufe0e 11', '1 game (1 lost)']]


def test_close_inside_closes_the_groups_inside_and_leaves_the_group_open(page):
    """QF05: the newest year stays open and shows its month closed."""
    rows, table = page("closeInside('2027'), [ROWS(), TABLE()]")

    assert rows[1] == '▽ 2027 2 games (1 won, 1 lost)|▶\ufe0e 01|2 games (1 won, 1 lost)'
    assert '<button class="in" data-inside="2027">Open all inside</button>' in table


def test_only_open_years_and_months_have_the_button(page):
    """QF05: a day has no group inside it, and a closed group is opened by its label."""
    table = page('TABLE()', lang='ja')

    assert table.count('<button class="in"') == 2
    assert '<button class="in" data-fold="2027">中を閉じる</button>' in table and '<button class="in" data-fold="2027-01">中を閉じる</button>' in table


def test_open_all_and_close_all_work_on_the_whole_list(page):
    """QF05: open all shows every game; close all leaves one row for each year."""
    opened, closed = page('[(openAll(), ROWS()), (closeAll(), ROWS())]')

    assert [r.split('|')[3] for r in opened[1:]] == ['12:14', '10:00', '23:15', '14:50', '09:00']
    assert closed[1:] == ['▶\ufe0e 2027|2 games (1 won, 1 lost)', '▶\ufe0e 2026|3 games (1 won, 1 lost, 1 no result)']


def test_open_all_is_kept_for_the_tab(page):
    """QF05, QA04 AC-1-5: what the buttons open and close is kept like a click on a label."""
    session = page("openAll(), closeInside('2026'), sessionStorage.data")

    assert sorted(json.loads(session['aoe2-recap-open'])['open']) == ['2026', '2027', '2027-01', '2027-01-01']


def test_the_buttons_at_the_top_are_wired(page):
    """QF05: the two buttons at the top of the page call open all and close all."""
    rows = page("document.getElementById('close-all').onclick(), document.getElementById('open-all').onclick(), ROWS()")

    assert len(rows) == 6
