"""The power panel of the report page (report.html) run outside a browser.

The script of the panel sits between two marks in the page. It is cut out and run by Node.js with hand-made data and
the language tables of the tool; the whole page needs a canvas. The tests are skipped where Node.js is not installed.
"""

import json
import shutil
import subprocess
from importlib import resources

import pytest

from aoe2_recap.i18n import page_script

NODE = shutil.which('node')
pytestmark = pytest.mark.skipif(NODE is None, reason='Node.js is not installed')

RUNNER = r"""
const fs = require('fs'), vm = require('vm');
const [i18n, page, data, lang, storage, expr] = process.argv.slice(2);
const html = fs.readFileSync(page, 'utf8');
const block = html.slice(html.indexOf('// ---- power ----'), html.indexOf('// ---- end of power ----'));
const els = {};
globalThis.document = { documentElement: { lang: '' }, querySelectorAll: () => [], getElementById: id => els[id] ??= { id, innerHTML: '' } };
globalThis.localStorage = { data: JSON.parse(storage), getItem(k) { return k in this.data ? this.data[k] : null; }, setItem(k, v) { this.data[k] = String(v); } };
globalThis.location = { hash: '#lang=' + lang };
globalThis.history = { replaceState() {} };
vm.runInThisContext(fs.readFileSync(i18n, 'utf8'));
vm.runInThisContext('const D = ' + data + '; const $ = id => document.getElementById(id); let now = 0;');
vm.runInThisContext(block);
vm.runInThisContext('Object.assign(TERR, D.terr)');
console.log(JSON.stringify(vm.runInThisContext(expr)));
"""

PLAYERS = [dict(n=1, name='nemo', color='#3b82f6'), dict(n=2, name='<Saladin>', color='#ef4444')]


def _data(duration=90_000, terr=None, **measures):
    """Report data with two players and four moments (0:00, 0:30, 1:00 and the end at 1:30). A measure not given is 0."""
    power = {m: {'1': [0] * 4, '2': [0] * 4} for m in ('army', 'stock', 'gather', 'mil', 'civ', 'offense')}
    for m, (one, two) in measures.items():
        power[m] = {'1': one, '2': two}
    return dict(duration=duration, players=PLAYERS, power=dict(step=30_000, **power), terr=terr or {'1': [0, 0, 0], '2': [0, 0, 0]})


@pytest.fixture
def panel(tmp_path):
    """Run an expression in the script of the panel: panel(expr, data, lang, storage). Returns its value."""
    runner, i18n = tmp_path / 'runner.js', tmp_path / 'i18n.js'
    runner.write_text(RUNNER, encoding='utf-8')
    pkg = resources.files('aoe2_recap')
    i18n.write_text(page_script() + '\n' + (pkg / 'i18n.js').read_text(encoding='utf-8'), encoding='utf-8')

    def run(expr, data=None, lang='en', storage=None):
        got = subprocess.run([NODE, str(runner), str(i18n), str(pkg / 'report.html'), json.dumps(data or _data()), lang,
                              json.dumps(storage or {}), expr], capture_output=True, text=True, encoding='utf-8')
        assert got.returncode == 0, got.stderr
        return json.loads(got.stdout)

    return run


def _shares(rows):
    return {r['key']: r['share'] and {p: round(v, 3) for p, v in r['share'].items()} for r in rows}


def test_the_measures_come_in_a_fixed_order(panel):
    """QA06 AC-1-8: overall first, then the six measures it is made of."""
    assert [r['key'] for r in panel('powerAt(0)')] == ['overall', 'terr', 'army', 'econ', 'mil', 'civ', 'offense']


def test_a_share_is_the_value_over_the_sum_of_all_players(panel):
    """QA06 AC-1-1: army 300 against 100 is 75% and 25%; territory comes from the counts of the page."""
    data = _data(army=([300] * 4, [100] * 4), terr={'1': [10, 10, 10], '2': [30, 30, 30]})
    shares = _shares(panel('powerAt(0)', data))

    assert shares['army'] == {'1': 0.75, '2': 0.25} and shares['terr'] == {'1': 0.25, '2': 0.75}


def test_the_values_follow_the_time(panel):
    """QA06 AC-1-8: the value of the time step the moment falls in, and the last value at the end of the game."""
    data = _data(army=([100, 100, 100, 0], [0, 100, 300, 100]), terr={'1': [1, 1, 3], '2': [1, 3, 1]})
    at = [_shares(panel(f'powerAt({t})', data)) for t in (0, 29_999, 30_000, 60_000, 89_999, 90_000)]

    assert [a['army']['1'] for a in at] == [1, 1, 0.5, 0.25, 0.25, 0]
    assert [a['terr']['1'] for a in at] == [0.5, 0.5, 0.5, 0.25, 0.25, 0.75]


def test_economy_is_the_mean_of_the_stock_share_and_the_gatherer_share(panel):
    """QA06 AC-1-3: 75% of the stock and 25% of the gatherers give 50%."""
    data = _data(stock=([300] * 4, [100] * 4), gather=([5] * 4, [15] * 4))

    assert _shares(panel('powerAt(0)', data))['econ'] == {'1': 0.5, '2': 0.5}


def test_economy_uses_one_share_alone_when_the_other_sum_is_zero(panel):
    """QA06 AC-1-3: nobody gathering: the stock decides; nothing at all: no share."""
    only_stock = _data(stock=([300] * 4, [100] * 4))

    assert _shares(panel('powerAt(0)', only_stock))['econ'] == {'1': 0.75, '2': 0.25}
    assert _shares(panel('powerAt(0)'))['econ'] is None


def test_overall_is_the_mean_of_the_shares_that_exist(panel):
    """QA06 AC-1-7: army 100% and military production 50%; the four measures that are 0 for all are left out."""
    data = _data(army=([100] * 4, [0] * 4), mil=([2] * 4, [2] * 4))
    shares = _shares(panel('powerAt(0)', data))

    assert shares['overall'] == {'1': 0.75, '2': 0.25}
    assert [k for k, v in shares.items() if v is None] == ['terr', 'econ', 'civ', 'offense']


def test_overall_has_no_share_when_every_measure_is_zero(panel):
    """QA06 AC-1-7: the very start of a game."""
    assert _shares(panel('powerAt(0)'))['overall'] is None


def test_the_tip_of_a_part_gives_the_value_behind_the_share(panel):
    """QA06 AC-1-8: the value of each measure in words; the overall measure has none."""
    data = _data(army=([300] * 4, [100] * 4), stock=([500] * 4, [0] * 4), gather=([7] * 4, [0] * 4), mil=([3] * 4, [0] * 4),
                 offense=([4] * 4, [0] * 4), terr={'1': [12, 12, 12], '2': [0, 0, 0]})
    tips = {r['key']: r['tip']['1'] for r in panel('powerAt(0)', data)}

    assert tips == {'overall': '', 'terr': ' (12 tiles)', 'army': ' (worth 300)', 'econ': ' (500 in stock, 7 gathering)',
                    'mil': ' (3 at once)', 'civ': ' (0 at once)', 'offense': ' (4 in 5 min)'}


def test_bars_have_one_part_per_player_with_a_share(panel):
    """QA06 AC-1-8, AC-2-1: widths in percent, the player's color, and the tip with the name made safe for HTML."""
    data = _data(army=([300] * 4, [100] * 4))
    html = panel("powerHtml(powerAt(0), 'bar')", data)

    assert '<div class="pw k-army"><span class="pl" data-tip="Cost of the military units alive, a little lower for wounded units">Army</span>' in html
    assert '<i style="width:75.00%;background:#3b82f6" data-tip="nemo: 75% (worth 300)">75%</i>' in html
    assert '<i style="width:25.00%;background:#ef4444" data-tip="&lt;Saladin>: 25% (worth 100)">25%</i>' in html
    assert html.count('<div class="pw ') == 7


def test_bars_leave_a_measure_without_values_empty(panel):
    """QA06 AC-1-7, AC-2-1: an empty bar, and no part for a player with a share of 0."""
    data = _data(army=([100] * 4, [0] * 4))
    html = panel("powerHtml(powerAt(0), 'bar')", data)

    assert '>Offense</span><span class="pb"></span></div>' in html
    assert html.count('<i ') == 2  # overall and army, player 1 only


def test_a_small_part_has_no_number_written_in_it(panel):
    """QA06 AC-2-1: under 8% the percent is only in the tip."""
    html = panel("powerHtml(powerAt(0), 'bar')", _data(army=([95] * 4, [5] * 4)))

    assert 'data-tip="&lt;Saladin>: 5% (worth 5)"></i>' in html


def test_pies_show_the_same_shares(panel):
    """QA06 AC-2-1: one pie per measure; a slice per player, a full circle for 100%, a gray circle for no values."""
    data = _data(army=([300] * 4, [100] * 4), mil=([2] * 4, [0] * 4))
    html = panel("powerHtml(powerAt(0), 'pie')", data)

    assert html.count('<figure class="pie ') == 7
    assert '<path d="M0 0L0.0000 -1.0000A1 1 0 1 1 -1.0000 0.0000Z" fill="#3b82f6" data-tip="nemo: 75% (worth 300)"/>' in html
    assert '<path d="M0 0L-1.0000 0.0000A1 1 0 0 1 -0.0000 -1.0000Z" fill="#ef4444" data-tip="&lt;Saladin>: 25% (worth 100)"/>' in html
    assert '<circle r="1" fill="#3b82f6" data-tip="nemo: 100% (2 at once)"/><text x="0.000" y="0.070">100%</text>' in html
    assert '<text x="0.438" y="0.508">75%</text>' in html and '<text x="-0.438" y="-0.368">25%</text>' in html
    assert '<circle r="1" class="none"/></svg><figcaption data-tip="Units killed and buildings razed in the last 5 minutes">Offense</figcaption>' in html


def test_the_panel_is_written_in_the_chosen_language(panel):
    """QA06 AC-3-2: labels and tips come from the language file."""
    html = panel("powerHtml(powerAt(0), 'bar')", _data(army=([300] * 4, [100] * 4)), lang='ja')

    assert '>軍隊力</span>' in html and 'data-tip="nemo: 75% (価値300)"' in html


def test_the_panel_is_written_again_only_when_the_step_the_form_or_the_language_changes(panel):
    """QA06 AC-1-8: playback calls drawPower() on every frame; the panel is rewritten once per time step."""
    data = _data(army=([300, 100, 100, 100], [100] * 4))
    seen = panel("(() => { const el = $('power'), out = []; for (const t of [0, 10000, 30000, 30001, 90000]) { el.innerHTML = ''; drawPower(t); out.push(el.innerHTML != ''); } "
                 "el.innerHTML = ''; setPowerMode('bar'); out.push(el.innerHTML.includes('pw k-army')); el.innerHTML = ''; LANG = 'ja'; drawPower(90000); out.push(el.innerHTML.includes('軍隊力')); return out; })()", data)

    assert seen == [True, False, True, False, True, True, True]


def test_the_form_is_kept_by_the_browser(panel):
    """QA06 AC-2-1, AC-2-2: pie charts at first; the chosen form is written under one key and read by the next page."""
    first, kept = panel("[powerMode, (setPowerMode('bar'), localStorage.data)]")

    assert first == 'pie' and kept == {'aoe2-recap-power': 'bar'}
    assert panel('powerMode', storage={'aoe2-recap-power': 'bar'}) == 'bar'


@pytest.mark.parametrize('kept', ['', 'donut', '{"a":1}'])
def test_a_kept_form_that_cannot_be_read_means_pie_charts(panel, kept):
    """QA06 AC-2-2: anything but the bar form is pie charts."""
    assert panel('powerMode', storage={'aoe2-recap-power': kept}) == 'pie'


def test_data_without_the_measures_draws_no_panel(panel):
    """QA06 AC-1-9: a page given data of an older report leaves the panel alone."""
    data = _data()
    del data['power']

    assert panel("(drawPower(0), $('power').innerHTML)", data) == ''
