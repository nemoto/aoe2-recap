import json
import re
import sys

import pytest

from aoe2_recap import cli, logfile

HOOK = '    HunnicHorseGraphic(playerId);\n}'
BASE_FX = 'void EffectFunction2(int playerId)\n{\n' + HOOK + '\n'
GAME_ONE = [0, 4, 2, 120, 120, 1, 60000, 0]
GAME_TWO = [0, 4, 2, 120, 120, 1, 120000, 0]
FIRST, SECOND = '20261221-145023', '20261221-160000'


@pytest.fixture
def user(tmp_path, monkeypatch):
    """A game user folder and a data folder of our own, both empty."""
    folder = tmp_path / 'users/76561190000000000'
    for name in ('profile', 'savegame', 'mods/local'):
        (folder / name).mkdir(parents=True)
    data = tmp_path / 'data'
    (data / 'reports').mkdir(parents=True)
    monkeypatch.setattr(cli, 'user_dir', lambda: folder)
    monkeypatch.setattr(cli, 'DATA', data)
    monkeypatch.setattr(cli, 'LOGS', data / 'logs')
    monkeypatch.setattr(cli, 'OUT', data / 'reports')
    monkeypatch.setattr(cli, 'record_map', lambda path: 'Highland')
    return folder


@pytest.fixture
def game(tmp_path, monkeypatch):
    """The two parts of the game installation that install reads."""
    folder = tmp_path / 'game'
    (folder / 'resources/_common/dat').mkdir(parents=True)
    (folder / 'resources/_common/xs').mkdir(parents=True)
    (folder / 'resources/_common/dat/empires2_x2_p1.dat').write_bytes(b'dat')
    (folder / 'resources/_common/dat/maps.json').write_text('{}', encoding='utf-8')
    (folder / 'resources/_common/xs/Effects.xs').write_text(BASE_FX, encoding='utf-8')
    monkeypatch.setattr(cli, 'GAME', folder)
    return folder


def _replay(user, stamp):
    day, clock = stamp.split('-')
    name = f'SP Replay v101.103 @{day[:4]}.{day[4:6]}.{day[6:]} {clock}.aoe2record'
    (user / 'savegame' / name).write_bytes(b'replay ' + stamp.encode())


def _stored(logs):
    return sorted(f.name for f in logs.iterdir() if f.is_file())


# ---- US-1: the mod ----

def test_build_effects_appends_the_script_and_enables_its_rules():
    """E01 AC-1-1: the game's file, the hook that enables both rules, then the recording script."""
    script = cli.XS_SOURCE.read_text(encoding='utf-8')

    got = cli.build_effects(BASE_FX, script)

    hooked = '    HunnicHorseGraphic(playerId);\n    xsEnableRule("a2LogRule");\n    xsEnableRule("a2ScanRule");\n}'
    assert got.startswith('void EffectFunction2(int playerId)\n{\n' + hooked)
    assert 'rule a2LogRule' in got and 'rule a2ScanRule' in got
    assert 'void main()' not in got


def test_build_effects_stops_when_the_hook_line_is_missing():
    """E01 AC-1-2: a game file without the expected line is refused."""
    script = cli.XS_SOURCE.read_text(encoding='utf-8')

    with pytest.raises(SystemExit, match='Effects.xs is not what this tool expects'):
        cli.build_effects('void EffectFunction2(int playerId)\n{\n}\n', script)


def test_install_writes_the_mod_folder(user, game):
    """E01 AC-1-3: info.json, the copied dat folder and the built Effects.xs."""
    cli.install()

    mod = user / 'mods/local/A2LOG Recorder'
    assert json.loads((mod / 'info.json').read_text(encoding='utf-8'))['Title'] == 'A2LOG Recorder'
    assert (mod / 'resources/_common/dat/empires2_x2_p1.dat').read_bytes() == b'dat'
    assert 'xsEnableRule("a2LogRule");' in (mod / 'resources/_common/xs/Effects.xs').read_text(encoding='utf-8')


def test_check_mod_is_silent_while_the_game_files_are_unchanged(user, game, capsys):
    """E01 AC-1-3: nothing to report right after install."""
    cli.install()
    capsys.readouterr()

    cli.check_mod()

    assert capsys.readouterr().out == ''


def test_check_mod_reports_changed_game_files(user, game, capsys):
    """E01 AC-1-3: a game update changes the files the mod was built from."""
    cli.install()
    capsys.readouterr()
    (game / 'resources/_common/dat/empires2_x2_p1.dat').write_bytes(b'updated dat')

    cli.check_mod()

    assert 'aoe2-recap install' in capsys.readouterr().out


# ---- US-2: collecting ----

def test_collect_pairs_games_with_replays_from_the_newest(user):
    """E01 AC-2-3: two games in one file, two replay files; stored under the replay's start time and the map."""
    _replay(user, FIRST)
    _replay(user, SECOND)
    logfile.write_ints(user / 'profile/Highland.xsdat', GAME_ONE + GAME_TWO)

    done = cli.collect()

    assert [f.name for f in done] == [f'{FIRST}_Highland.xsdat', f'{SECOND}_Highland.xsdat']
    assert logfile.read_ints(cli.LOGS / f'{FIRST}_Highland.xsdat') == GAME_ONE
    assert logfile.read_ints(cli.LOGS / f'{SECOND}_Highland.xsdat') == GAME_TWO
    assert (cli.LOGS / f'{SECOND}_Highland.aoe2record').read_bytes() == b'replay ' + SECOND.encode()


def test_collect_stores_a_game_without_replay_as_unpaired(user):
    """E01 AC-2-4: one replay file for two games; the older game has none and gets no report."""
    _replay(user, SECOND)
    logfile.write_ints(user / 'profile/Highland.xsdat', GAME_ONE + GAME_TWO)

    done = cli.collect()

    assert [f.name for f in done] == [f'{SECOND}_Highland.xsdat']
    unpaired = [f for f in cli.LOGS.glob('unpaired-*_Highland.xsdat')]
    assert [logfile.read_ints(f) for f in unpaired] == [GAME_ONE]


def test_collect_moves_the_original_file_to_raw(user):
    """E01 AC-2-5: the profile folder is empty afterwards and the original is kept."""
    _replay(user, FIRST)
    logfile.write_ints(user / 'profile/Highland.xsdat', GAME_ONE)

    cli.collect()

    assert list((user / 'profile').iterdir()) == []
    assert [logfile.read_ints(f) for f in (cli.LOGS / 'raw').iterdir()] == [GAME_ONE]


def test_collect_does_not_store_a_collected_game_twice(user):
    """E01 AC-2-5: the same game shows up again in the profile folder."""
    _replay(user, FIRST)
    logfile.write_ints(user / 'profile/Highland.xsdat', GAME_ONE)
    cli.collect()
    logfile.write_ints(user / 'profile/Highland.xsdat', GAME_ONE)

    done = cli.collect()

    assert done == []
    assert _stored(cli.LOGS) == [f'{FIRST}_Highland.aoe2record', f'{FIRST}_Highland.xsdat']


def test_collect_leaves_files_of_other_scripts_alone(user):
    """E01 AC-2-6: a .xsdat that does not start with our header record."""
    other = user / 'profile/Other.xsdat'
    logfile.write_ints(other, [7, 7, 7, 7])

    done = cli.collect()

    assert done == []
    assert logfile.read_ints(other) == [7, 7, 7, 7]


@pytest.mark.parametrize('ints, expected', [(GAME_ONE, True), ([0, 4], False), ([0, 0, 2], False), ([0, 4, 9], False), ([1, 4, 2], False)])
def test_is_our_log_checks_the_header_record(tmp_path, ints, expected):
    """E01 AC-2-6: header kind, a plausible version and 1 to 8 players."""
    path = tmp_path / 'a.xsdat'
    logfile.write_ints(path, ints)

    assert cli.is_our_log(path) is expected


def test_record_stamp_reads_the_start_time_from_the_file_name():
    """E01 AC-2-3: the name the game gives a replay file."""
    assert cli.record_stamp('SP Replay v101.103.57257.0 @2026.12.21 145023.aoe2record') == FIRST


def test_record_stamp_is_none_for_other_names():
    assert cli.record_stamp('rec.aoe2record') is None


# ---- US-4: pages ----

def test_page_embeds_data_and_languages_and_refers_to_nothing_external():
    """E01 AC-4-1: one file with everything inside."""
    html = cli._page('report.html', {'map': 'Arabia', 'text': '</script>'})

    assert '"map":"Arabia"' in html
    assert '<\\/script>' in html
    assert 'const LOCALES = {"en":' in html and '"ja":' in html
    assert re.findall(r'(?:src|href)\s*=\s*"(?:https?:)?//[^"]*"', html) == []
    assert re.findall(r'<link\b|<script\s+src', html) == []


def _summary(out, page, minutes, fmt=cli.SUMMARY_FORMAT):
    data = dict(page=page, duration=minutes * 60000, started='', map='Arabia', result='none', players=[], names={})
    if fmt is not None:
        data['format'] = fmt
    (out / page.replace('.html', '.json')).write_text(json.dumps(data), encoding='utf-8')


def _listed(index):
    blob = re.search(r'const GAMES = (\[.*?\]);\n', index.read_text(encoding='utf-8')).group(1)
    return [g['page'] for g in json.loads(blob)]


def test_build_index_lists_long_enough_games_newest_first(user):
    """E01 AC-4-2: the default minimum is 5 minutes."""
    _summary(cli.OUT, '20261221-100000_Arabia.html', 30)
    _summary(cli.OUT, '20261222-100000_Arabia.html', 5)
    _summary(cli.OUT, '20261223-100000_Arabia.html', 4)

    assert _listed(cli.build_index()) == ['20261222-100000_Arabia.html', '20261221-100000_Arabia.html']


def test_build_index_leaves_out_summaries_of_an_older_format(user, capsys):
    """E01 AC-4-2: such reports need a rebuild, and the command says so."""
    _summary(cli.OUT, '20261221-100000_Arabia.html', 30)
    _summary(cli.OUT, '20261222-100000_Arabia.html', 30, fmt=None)

    index = cli.build_index()

    assert _listed(index) == ['20261221-100000_Arabia.html']
    assert 'aoe2-recap rebuild' in capsys.readouterr().out


def test_view_opens_the_list_in_the_browser(user, monkeypatch, mocker):
    """E01 AC-4-3: the list page is handed to the default browser."""
    opened = mocker.patch.object(cli.webbrowser, 'open')
    monkeypatch.setattr(sys, 'argv', ['aoe2-recap', 'view'])

    cli.main()

    opened.assert_called_once_with((cli.OUT / 'index.html').as_uri())


def test_view_no_open_only_prints_the_path(user, monkeypatch, mocker, capsys):
    """E01 AC-4-3: --no-open."""
    opened = mocker.patch.object(cli.webbrowser, 'open')
    monkeypatch.setattr(sys, 'argv', ['aoe2-recap', 'view', '--no-open'])

    cli.main()

    opened.assert_not_called()
    assert capsys.readouterr().out.strip() == str(cli.OUT / 'index.html')


# ---- US-6: removing ----

def _mod_list(user):
    mods = [dict(Path='local/Other Mod', Priority=1), dict(Path='local/A2LOG Recorder', Priority=2),
            dict(Path='subscribed/123_Texts', Priority=3)]
    status = user / 'mods/mod-status.json'
    status.write_text(json.dumps(dict(Mods=mods)), encoding='utf-8')
    (user / 'mods/local/A2LOG Recorder').mkdir()
    return status


def test_uninstall_removes_the_mod_and_only_its_entry(user, monkeypatch):
    """E01 AC-6-1: other mods stay, priorities are renumbered, the old list is saved."""
    status = _mod_list(user)
    monkeypatch.setattr(cli, '_game_running', lambda: False)

    cli.uninstall()

    left = [(m['Path'], m['Priority']) for m in json.loads(status.read_text(encoding='utf-8'))['Mods']]
    assert left == [('local/Other Mod', 1), ('subscribed/123_Texts', 2)]
    assert not (user / 'mods/local/A2LOG Recorder').exists()
    assert len(list(cli.DATA.glob('mod-status.*.json'))) == 1


def test_uninstall_refuses_while_the_game_is_running(user, monkeypatch):
    """E01 AC-6-2: nothing is changed."""
    status = _mod_list(user)
    before = status.read_text(encoding='utf-8')
    monkeypatch.setattr(cli, '_game_running', lambda: True)

    with pytest.raises(SystemExit, match='while the game is running'):
        cli.uninstall()

    assert (user / 'mods/local/A2LOG Recorder').exists()
    assert status.read_text(encoding='utf-8') == before
