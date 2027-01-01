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
    monkeypatch.setattr(cli, '_game_running', lambda: False)
    monkeypatch.setattr(cli.time, 'sleep', lambda seconds: None)
    monkeypatch.setattr(cli, 'MAC', True)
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


def test_report_page_has_the_power_panel_between_the_map_and_the_charts():
    """QA06 AC-1-8, AC-1-9: the panel is part of the one file, after the map and before the charts."""
    html = cli._page('report.html', {'power': {'step': 30000}})

    assert html.index('<canvas id="map">') < html.index('<div id="power">') < html.index('<div class="charts">')
    assert '"power":{"step":30000}' in html
    assert re.findall(r'(?:src|href)\s*=\s*"(?:https?:)?//[^"]*"', html) == []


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


# ---- QA02: view collects first ----

NOTICE = 'Not collecting: a game is in progress. Run again after the game ends'
CHECKING = 'Checking whether a game is in progress'
RUNNING = 'Age of Empires II is running'


@pytest.fixture
def built(monkeypatch):
    """Replace build() with a recorder that prints one line, as build() does; the paths it was called with are collected in the list."""
    calls = []

    def record(log):
        calls.append(log)
        print(f'built {log.name}')

    monkeypatch.setattr(cli, 'build', record)
    return calls


def _run(monkeypatch, *args):
    monkeypatch.setattr(sys, 'argv', ['aoe2-recap', *args])
    cli.main()


def _one_game(user):
    _replay(user, FIRST)
    logfile.write_ints(user / 'profile/Highland.xsdat', GAME_ONE)


def _playing(user, monkeypatch):
    """The game is running and its script appends to the log every time the watcher waits. Returns the waits."""
    waits = []

    def wait(seconds):
        waits.append(seconds)
        with open(user / 'profile/Highland.xsdat', 'ab') as log:
            log.write(b'\0\0\0\0')

    monkeypatch.setattr(cli, '_game_running', lambda: True)
    monkeypatch.setattr(cli.time, 'sleep', wait)
    return waits


def _idle(monkeypatch):
    """The game is running but nothing is written. Returns the waits."""
    waits = []
    monkeypatch.setattr(cli, '_game_running', lambda: True)
    monkeypatch.setattr(cli.time, 'sleep', waits.append)
    return waits


def test_view_runs_its_steps_in_order(user, monkeypatch):
    """QA02 AC-1-1: running check, mod check, collecting, one build per collected log, the list, then the browser."""
    calls = []
    first, second = cli.LOGS / 'a.xsdat', cli.LOGS / 'b.xsdat'
    index = cli.OUT / 'index.html'
    monkeypatch.setattr(cli, '_game_running', lambda: calls.append('running') or False)
    monkeypatch.setattr(cli, 'check_mod', lambda: calls.append('check_mod'))
    monkeypatch.setattr(cli, 'collect', lambda: calls.append('collect') or [first, second])
    monkeypatch.setattr(cli, 'paired_logs', lambda: [first, second])
    monkeypatch.setattr(cli, 'build', lambda log: calls.append(f'build {log.name}'))
    monkeypatch.setattr(cli, 'build_index', lambda: calls.append('build_index') or index)
    monkeypatch.setattr(cli.webbrowser, 'open', lambda url: calls.append(f'open {url}'))

    _run(monkeypatch, 'view')

    assert calls == ['running', 'check_mod', 'collect', 'build a.xsdat', 'build b.xsdat', 'build_index', f'open {index.as_uri()}']


def test_view_stops_without_opening_the_list_when_collecting_fails(user, monkeypatch, mocker):
    """QA02 AC-1-1: a failure of collecting is not caught; the list is neither rebuilt nor opened."""
    opened = mocker.patch.object(cli.webbrowser, 'open')
    rebuilt = mocker.patch.object(cli, 'build_index')

    def fail():
        raise SystemExit('game user folders not found')

    monkeypatch.setattr(cli, 'collect', fail)

    with pytest.raises(SystemExit):
        _run(monkeypatch, 'view')

    rebuilt.assert_not_called()
    opened.assert_not_called()


def test_view_no_open_still_collects_and_builds(user, monkeypatch, mocker, built):
    """QA02 AC-1-2: --no-open skips only the browser."""
    opened = mocker.patch.object(cli.webbrowser, 'open')
    _one_game(user)

    _run(monkeypatch, 'view', '--no-open')

    assert (cli.LOGS / f'{FIRST}_Highland.xsdat').is_file()
    assert (user / 'profile/Highland.xsdat').exists() is False
    assert built == [cli.LOGS / f'{FIRST}_Highland.xsdat']
    opened.assert_not_called()


@pytest.mark.parametrize('option', ['--no-collect', '--skip-collect'])
def test_view_has_no_option_that_skips_collecting(user, monkeypatch, option):
    """QA02 AC-1-2: the parser refuses an option to skip collecting."""
    with pytest.raises(SystemExit) as stopped:
        _run(monkeypatch, 'view', option)

    assert stopped.value.code == 2


def test_view_prints_progress_to_stderr_and_only_the_path_to_stdout(user, monkeypatch, mocker, capsys, built):
    """QA02 AC-1-3: standard output is one line, the path of the list."""
    mocker.patch.object(cli.webbrowser, 'open')
    _one_game(user)

    _run(monkeypatch, 'view', '--no-open')

    got = capsys.readouterr()
    assert got.out == f'{cli.OUT / "index.html"}\n'
    assert f'Collected: {FIRST}_Highland.xsdat' in got.err
    assert f'built {FIRST}_Highland.xsdat' in got.err


def test_view_reports_nothing_to_collect_on_stderr(user, monkeypatch, mocker, capsys, built):
    """QA02 AC-1-3: the message of an empty collect is progress too."""
    mocker.patch.object(cli.webbrowser, 'open')

    _run(monkeypatch, 'view', '--no-open')

    got = capsys.readouterr()
    assert got.out == f'{cli.OUT / "index.html"}\n'
    assert 'No logs to collect' in got.err


def test_collect_command_collects_builds_and_prints_to_stdout(user, monkeypatch, capsys, built):
    """QA02 AC-2-1: collect keeps its steps and its output on standard output."""
    _one_game(user)

    _run(monkeypatch, 'collect')

    got = capsys.readouterr()
    assert built == [cli.LOGS / f'{FIRST}_Highland.xsdat']
    assert f'Collected: {FIRST}_Highland.xsdat' in got.out
    assert f'List: {cli.OUT / "index.html"} (open it with: aoe2-recap view)' in got.out
    assert (cli.OUT / 'index.html').is_file()
    assert got.err == ''


@pytest.mark.parametrize('args', [('collect',), ('view', '--no-open')])
def test_collect_and_view_call_the_same_collecting_function(user, monkeypatch, mocker, args):
    """QA02 AC-2-2: one function does the collecting for both commands."""
    mocker.patch.object(cli.webbrowser, 'open')
    calls = []
    monkeypatch.setattr(cli, 'collect_and_build', lambda: calls.append(args[0]) or True)

    _run(monkeypatch, *args)

    assert calls == [args[0]]


def test_collect_does_nothing_while_the_game_is_running(user, monkeypatch, capsys, built):
    """QA02 AC-3-1: the notice on standard output; no file moved, no report, no list."""
    _one_game(user)
    _playing(user, monkeypatch)
    mod_checked = []
    monkeypatch.setattr(cli, 'check_mod', lambda: mod_checked.append(True))

    _run(monkeypatch, 'collect')

    out = capsys.readouterr().out
    assert NOTICE in out
    assert 'List:' not in out
    assert mod_checked == []
    assert (user / 'profile/Highland.xsdat').is_file()
    assert not cli.LOGS.exists() or list(cli.LOGS.iterdir()) == []
    assert built == []
    assert not (cli.OUT / 'index.html').exists()


def test_view_while_the_game_is_running_rebuilds_the_list_and_opens_it(user, monkeypatch, mocker, capsys, built):
    """QA02 AC-3-2: the notice on standard error; the log stays; the list is rebuilt and opened."""
    opened = mocker.patch.object(cli.webbrowser, 'open')
    _one_game(user)
    _playing(user, monkeypatch)

    _run(monkeypatch, 'view')

    got = capsys.readouterr()
    assert NOTICE in got.err
    assert NOTICE not in got.out
    assert (user / 'profile/Highland.xsdat').is_file()
    assert not cli.LOGS.exists() or list(cli.LOGS.iterdir()) == []
    assert built == []
    assert (cli.OUT / 'index.html').is_file()
    opened.assert_called_once_with((cli.OUT / 'index.html').as_uri())


def test_view_no_open_while_the_game_is_running_prints_only_the_path(user, monkeypatch, mocker, capsys, built):
    """QA02 AC-3-2: with --no-open standard output is the path and the browser is not opened."""
    opened = mocker.patch.object(cli.webbrowser, 'open')
    _one_game(user)
    _playing(user, monkeypatch)

    _run(monkeypatch, 'view', '--no-open')

    got = capsys.readouterr()
    assert got.out == f'{cli.OUT / "index.html"}\n'
    assert NOTICE in got.err
    opened.assert_not_called()


def test_the_watching_stops_at_the_first_change(user, monkeypatch, capsys, built):
    """QA02 AC-3-3: a log that changes while it is watched means a game is in progress; the watching ends there."""
    _one_game(user)
    waits = _playing(user, monkeypatch)

    assert cli.game_in_progress() is True

    assert waits == [1]
    assert capsys.readouterr().out == f'{RUNNING}\n{CHECKING}.\n'


def test_collect_goes_on_when_no_log_changes_while_watched(user, monkeypatch, capsys, built):
    """QA02 AC-3-3: the game is running but the logs stay as they are for the whole watch, so they are collected."""
    _one_game(user)
    waits = _idle(monkeypatch)

    _run(monkeypatch, 'collect')

    out = capsys.readouterr().out
    assert waits == [1] * cli.CHECK_SECONDS
    assert out.startswith(f'{RUNNING}\n{CHECKING}{"." * cli.CHECK_SECONDS}\n')
    assert f'Collected: {FIRST}_Highland.xsdat' in out
    assert NOTICE not in out
    assert built == [cli.LOGS / f'{FIRST}_Highland.xsdat']


def test_view_prints_the_watching_on_stderr(user, monkeypatch, mocker, capsys, built):
    """QA02 AC-3-3: in view the line of the watching is progress, so standard output stays the path."""
    mocker.patch.object(cli.webbrowser, 'open')
    _one_game(user)
    _idle(monkeypatch)

    _run(monkeypatch, 'view', '--no-open')

    got = capsys.readouterr()
    assert got.out == f'{cli.OUT / "index.html"}\n'
    assert f'{RUNNING}\n{CHECKING}{"." * cli.CHECK_SECONDS}\n' in got.err


def test_no_watching_when_the_game_is_not_running(user, monkeypatch, capsys, built):
    """QA02 AC-3-4: one line says the game is not running and the logs are collected at once."""
    _one_game(user)
    waits = []
    monkeypatch.setattr(cli.time, 'sleep', waits.append)

    _run(monkeypatch, 'collect')

    out = capsys.readouterr().out
    assert waits == []
    assert out.startswith('Age of Empires II is not running\n')
    assert CHECKING not in out
    assert f'Collected: {FIRST}_Highland.xsdat' in out


def test_no_watching_when_there_is_no_log_to_collect(user, monkeypatch, capsys, built):
    """QA02 AC-3-4: with the game running and no log in its folder, one line says there is nothing to watch."""
    waits = _idle(monkeypatch)

    _run(monkeypatch, 'collect')

    out = capsys.readouterr().out
    assert waits == []
    assert CHECKING not in out
    assert out.startswith(f'{RUNNING}\nNo logs to collect\n')


def test_a_replay_file_still_being_written_means_a_game_is_in_progress(user, monkeypatch, capsys, built):
    """QA02 AC-3-3: the replay files are watched too, so a game whose replay is still growing is not collected."""
    _one_game(user)
    replay = next((user / 'savegame').glob('*.aoe2record'))

    def wait(seconds):
        with open(replay, 'ab') as out:
            out.write(b'more')

    monkeypatch.setattr(cli, '_game_running', lambda: True)
    monkeypatch.setattr(cli.time, 'sleep', wait)

    _run(monkeypatch, 'collect')

    assert NOTICE in capsys.readouterr().out
    assert (user / 'profile/Highland.xsdat').is_file()
    assert built == []


def test_other_systems_watch_without_asking_whether_the_app_is_running(user, monkeypatch, capsys, built):
    """QA02 AC-3-4: outside macOS the running check is not relied on; logs in the game folder are always watched."""
    _one_game(user)
    waits = []
    monkeypatch.setattr(cli, 'MAC', False)
    monkeypatch.setattr(cli, '_game_running', lambda: pytest.fail('the running check must not be used outside macOS'))
    monkeypatch.setattr(cli.time, 'sleep', waits.append)

    _run(monkeypatch, 'collect')

    out = capsys.readouterr().out
    assert waits == [1] * cli.CHECK_SECONDS
    assert out.startswith(f'{CHECKING}{"." * cli.CHECK_SECONDS}\n')
    assert f'Collected: {FIRST}_Highland.xsdat' in out


def test_a_file_that_vanishes_while_watched_means_a_game_is_in_progress(user, monkeypatch, capsys, built):
    """QA02 AC-3-5: a watched file that disappears is a change, not an error; nothing is collected."""
    _one_game(user)
    replay = next((user / 'savegame').glob('*.aoe2record'))
    extra = user / 'savegame' / 'SP Replay v101.103 @2026.12.24 100000.aoe2record'
    extra.write_bytes(b'another replay')
    monkeypatch.setattr(cli, '_game_running', lambda: True)
    monkeypatch.setattr(cli.time, 'sleep', lambda seconds: extra.unlink())

    _run(monkeypatch, 'collect')

    assert NOTICE in capsys.readouterr().out
    assert (user / 'profile/Highland.xsdat').is_file()
    assert replay.is_file()
    assert built == []


def test_a_file_that_stays_unreadable_does_not_block_collecting(user, monkeypatch, capsys, built):
    """QA02 AC-3-5: a file that cannot be read before and after is no change, so the logs are collected."""
    _one_game(user)
    (user / 'savegame' / 'gone.aoe2record').symlink_to(user / 'savegame' / 'nowhere')
    _idle(monkeypatch)

    _run(monkeypatch, 'collect')

    out = capsys.readouterr().out
    assert NOTICE not in out
    assert f'Collected: {FIRST}_Highland.xsdat' in out


TAIL = [1, 90000, 0, 1, 93000, 0]  # what the script goes on writing after the start of a game was collected
SCAN_TAIL = [7 * 16 + 3, 1, 70, 900, 40, 40, 0, 25, 0, 1, 21000, 1]  # the same during the scan: it starts with a NEW record


def test_collect_takes_the_games_after_a_log_that_starts_in_the_middle(user, capsys):
    """QA02 AC-2-3: a log without a header at the top is ours when a header follows; the games from there are collected."""
    _replay(user, FIRST)
    logfile.write_ints(user / 'profile/Highland.xsdat', TAIL + GAME_ONE)

    done = cli.collect()

    assert done == [cli.LOGS / f'{FIRST}_Highland.xsdat']
    assert logfile.read_ints(done[0]) == GAME_ONE
    assert 'Highland.xsdat starts in the middle of a game' in capsys.readouterr().out
    kept = list((cli.LOGS / 'raw').glob('*_Highland.xsdat'))
    assert [logfile.read_ints(f) for f in kept] == [TAIL + GAME_ONE]


def test_collect_takes_the_games_after_a_log_cut_during_the_scan(user):
    """QA02 AC-2-3: the part before the header may start with any record of ours, not only a tick."""
    _replay(user, FIRST)
    logfile.write_ints(user / 'profile/Highland.xsdat', SCAN_TAIL + GAME_ONE)

    done = cli.collect()

    assert [logfile.read_ints(f) for f in done] == [GAME_ONE]


def test_collect_leaves_a_log_that_is_only_the_rest_of_a_game(user, capsys):
    """QA02 AC-2-3: with no header anywhere there is no game to collect, so the file stays where it is."""
    logfile.write_ints(user / 'profile/Highland.xsdat', TAIL)

    assert cli.collect() == []
    assert (user / 'profile/Highland.xsdat').is_file()
    assert 'No logs to collect' in capsys.readouterr().out


@pytest.mark.parametrize('ints', [[1, 5, 0, 7, 7, 7], [1, 5, 0, 0, 999, 2, 120, 120, 1, 0, 0], [1, 5], [1, 40, 2, 0, 3, 2, 0, 0, 1, 0, 0],
                                  [1, 40, 2, 0, 3, 2, 120], [12, 0, 4, 2, 120, 120, 1, 0, 0], [5, 0, 1, 2, 3, 4],
                                  [5, 0, 4, 2, 120, 120, 1, 0, 0], [1, 5, 0, 0, 4, 2, 120, 120], [1, 5, 0, 0, 4, 2, 120, 120, 2, 0, 0],
                                  [1, 5, 0, 0, 4, 2, 120, 120, 1, 0, 9]])
def test_is_our_log_refuses_other_files_without_a_header_at_the_top(tmp_path, ints):
    """QA02 AC-2-3: a tick or NEW record at the top, complete records up to a plausible header, and the tick the script writes with it."""
    path = tmp_path / 'x.xsdat'
    logfile.write_ints(path, ints)

    assert cli.is_our_log(path) is False


def _collected(stamp):
    """A game already in logs/ with its replay file, as collect() leaves it."""
    cli.LOGS.mkdir(parents=True, exist_ok=True)
    log = cli.LOGS / f'{stamp}_Highland.xsdat'
    logfile.write_ints(log, GAME_ONE)
    log.with_suffix('.aoe2record').write_bytes(b'replay')
    return log


def _reported(log):
    (cli.OUT / f'{log.stem}.html').write_text('x', encoding='utf-8')
    _summary(cli.OUT, f'{log.stem}.html', 30)


def test_reports_missing_from_earlier_runs_are_built(user, monkeypatch, built):
    """QA02 AC-1-4: every collected game without a report gets one, not only the games collected this time."""
    done, missing = _collected(FIRST), _collected(SECOND)
    _reported(done)

    _run(monkeypatch, 'collect')

    assert built == [missing]


def test_a_report_without_its_summary_is_built_again(user, monkeypatch, built):
    """QA02 AC-1-4: the page and the summary for the list both count; one alone is a missing report."""
    log = _collected(FIRST)
    (cli.OUT / f'{log.stem}.html').write_text('x', encoding='utf-8')

    _run(monkeypatch, 'collect')

    assert built == [log]


def test_a_report_that_cannot_be_built_does_not_stop_the_others(user, monkeypatch, mocker, capsys):
    """QA02 AC-1-5: the failure is said in one line; the other reports are built and the list is opened."""
    opened = mocker.patch.object(cli.webbrowser, 'open')
    bad, good = _collected(FIRST), _collected(SECOND)
    made = []

    def build(log):
        if log == bad:
            raise ValueError('replay file is cut off')
        made.append(log)

    monkeypatch.setattr(cli, 'build', build)

    _run(monkeypatch, 'view')

    got = capsys.readouterr()
    assert f'Could not build the report of {bad.name}: ValueError: replay file is cut off' in got.err
    assert made == [good]
    assert got.out == f'{cli.OUT / "index.html"}\n'
    opened.assert_called_once_with((cli.OUT / 'index.html').as_uri())


def test_a_failed_report_is_tried_again_the_next_time(user, monkeypatch, capsys):
    """QA02 AC-1-5: nothing is remembered about a failure, so the next run builds the report once it can."""
    log = _collected(FIRST)
    outcomes = [ValueError('not yet'), None]
    made = []

    def build(path):
        outcome = outcomes.pop(0)
        if outcome:
            raise outcome
        made.append(path)

    monkeypatch.setattr(cli, 'build', build)

    _run(monkeypatch, 'collect')
    _run(monkeypatch, 'collect')

    assert made == [log]
    assert capsys.readouterr().out.count('Could not build the report of') == 1
