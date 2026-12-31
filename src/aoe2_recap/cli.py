"""Commands: install the recording script, collect the logs, build and open the reports."""

import argparse
import contextlib
import json
import re
import shutil
import struct
import subprocess
import sys
import time
import unicodedata
import webbrowser
import zlib
from importlib import resources
from collections import Counter
from pathlib import Path

from . import logfile
from .paths import CONFIG_FILE, DATA, GAME, LOGS, MIN_LISTED_MS, MOD_NAME, OUT, WINDOWS, XS_SOURCE, user_dir



def _nfc(text):
    return unicodedata.normalize('NFC', text)


def build_effects(base, a2log):
    """Return the game's Effects.xs with the recording code appended.

    Effects.xs is loaded automatically for every game, but rules in it do not run on their own.
    They are enabled with xsEnableRule from EffectFunction2 (the Dark Age effect), which the game
    calls at the start of a game.
    """
    hook = '    HunnicHorseGraphic(playerId);\n}'
    base = base.replace('\r\n', '\n')
    if base.count(hook) != 1 or 'void main()' not in a2log or '    a2Tick();' not in a2log:
        raise SystemExit('the game\'s Effects.xs is not what this tool expects (a game update may have changed it)')
    base = base.replace(hook, '    HunnicHorseGraphic(playerId);\n    xsEnableRule("a2LogRule");\n    xsEnableRule("a2ScanRule");\n}')
    init = '    a2CheckNewGame();\n    if (a2State < 0)\n    {\n        a2Init();\n    }\n'
    if a2log.count('    a2Scan();') != 1:
        raise SystemExit('a2log.xs is not what this tool expects')
    a2log = a2log.replace('void main()', 'void a2Init()').replace('    a2Tick();', init + '    a2Tick();').replace(
        '    a2Scan();', init + '    a2Scan();')
    return base + '\n// ==== aoe2-recap ====\n' + a2log


def _mod_dir():
    return user_dir() / 'mods/local' / MOD_NAME


def _game_running():
    if WINDOWS:  # not verified on a real Windows machine
        out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq AoE2DE_s.exe'], capture_output=True, text=True).stdout
        return 'AoE2DE_s.exe' in out
    return subprocess.run(['pgrep', '-x', 'Age Of Empires II'], capture_output=True).returncode == 0


def install():
    """Place the data mod that records games on standard maps. It is chosen with "Data Mod" in the game setup."""
    mod = _mod_dir()
    dat = GAME / 'resources/_common/dat/empires2_x2_p1.dat'
    fx = GAME / 'resources/_common/xs/Effects.xs'
    (mod / 'resources/_common/xs').mkdir(parents=True, exist_ok=True)
    shutil.rmtree(mod / 'resources/_common/drs', ignore_errors=True)
    (mod / 'resources/_common/xs' / XS_SOURCE.name).unlink(missing_ok=True)
    # A data mod cannot start a game without empires2_x2_p1.dat. Without the civilization and map
    # tables of the same folder, the loading screen comes up empty
    shutil.copytree(dat.parent, mod / 'resources/_common/dat', dirs_exist_ok=True)
    text = build_effects(fx.read_text(encoding='utf-8-sig'), XS_SOURCE.read_text(encoding='utf-8'))
    (mod / 'resources/_common/xs/Effects.xs').write_text(text, encoding='utf-8')
    (mod / 'info.json').write_text(json.dumps(dict(
        Author='Unpublished', CacheStatus=0, Title=MOD_NAME,
        Description='aoe2-recap: record units to .xsdat on any map')), encoding='utf-8')
    (mod / 'a2log-base.json').write_text(json.dumps(_base_state()), encoding='utf-8')
    print(f'Data mod placed: {mod}')
    print(f'Restart the game and choose "{MOD_NAME}" as the Data Mod in the game setup (achievements are disabled in such games)')


def _base_state():
    files = [GAME / 'resources/_common/dat/empires2_x2_p1.dat', GAME / 'resources/_common/xs/Effects.xs']
    return [[f.name, f.stat().st_size, int(f.stat().st_mtime)] for f in files]


def check_mod():
    """Check that the data mod was made from the game files as they are now."""
    state = _mod_dir() / 'a2log-base.json'
    if state.is_file() and json.loads(state.read_text(encoding='utf-8')) != _base_state():
        print('The game has been updated. Make the data mod again: aoe2-recap install')


def uninstall():
    if _game_running():
        raise SystemExit('Cannot remove the mod while the game is running. Quit the game first')
    root = user_dir() / 'mods'
    for d in (root / 'local' / MOD_NAME, root / 'subscribed' / MOD_NAME):
        shutil.rmtree(d, ignore_errors=True)
    status = root / 'mod-status.json'
    if status.is_file():
        data = json.loads(status.read_text(encoding='utf-8'))
        mods = [m for m in data.get('Mods', []) if MOD_NAME not in m.get('Path', '')]
        if len(mods) != len(data.get('Mods', [])):
            shutil.copyfile(status, DATA / f'mod-status.{time.strftime("%Y%m%d-%H%M%S")}.json')
            for k, m in enumerate(sorted(mods, key=lambda m: m.get('Priority', 0)), 1):
                m['Priority'] = k
            data['Mods'] = mods
            status.write_text(json.dumps(data, ensure_ascii=False, indent=4), encoding='utf-8')
    print(f'Data mod removed: {MOD_NAME}')


def is_our_log(path):
    """Whether a file is a log written by this tool's script (starts with a header word; version and player count look plausible).

    A file the script went on writing after its start was collected has no header at the top (ADR-0006).
    It counts as ours when it starts with a tick or a NEW record, complete records lead from there to a header
    whose map size is plausible too, and the header is followed by the tick with count 0 that the script writes with it.
    """
    with open(path, 'rb') as f:
        head = f.read(12)
    if len(head) < 12:
        return False
    kind, version, players = struct.unpack('<3i', head)
    if kind != 0:
        if kind != logfile.TICK and (kind & 15) != logfile.NEW:
            return False
        ints = logfile.read_ints(path)
        at = logfile.first_header(ints)
        if at is None or len(ints) < at + 8:
            return False
        version, players, width, height, tick, started, count = ints[at + 1:at + 8]
        return (1 <= version <= 100 and 1 <= players <= 8 and 1 <= width <= 1024 and 1 <= height <= 1024
                and tick == logfile.TICK and started >= 0 and count == 0)
    return 1 <= version <= 100 and 1 <= players <= 8


def record_map(path):
    """The map script name (without extension) a replay file (.aoe2record) was played on. None when unknown."""
    data = open(path, 'rb').read()
    try:
        head = zlib.decompressobj(-15).decompress(data[8:struct.unpack('<I', data[:4])[0]], 400_000)
    except (zlib.error, struct.error):
        return None
    if MOD_NAME.encode() in head[:8000]:  # a game with the data mod: look up the game's script file name by the standard map number
        from .reader import read_header
        try:
            map_id = read_header(path)['de']['rms_map_id']
        except Exception:
            return None
        for m in json.loads((GAME / 'resources/_common/dat/maps.json').read_text(encoding='utf-8'))['map_list']:
            if m.get('storage_id') == map_id:
                return Path(m['script_filename']).stem
        return None
    m = re.search(rb'RANDOM_MAPS.{0,8}?([^\x00:]+?)\.rms', head, re.S)
    return _nfc(m.group(1).decode('utf-8', 'replace')) if m else None


def record_stamp(path):
    """The start time in a replay file's name, as 20261221-145023."""
    m = re.search(r'@(\d{4})\.(\d\d)\.(\d\d) (\d{6})', Path(path).name)
    return f'{m[1]}{m[2]}{m[3]}-{m[4]}' if m else None


def collect():
    """Copy the logs piled up in the game folder into logs/, one file per game, and move the originals to logs/raw/.

    Returns the paths of the newly collected logs (.xsdat). The replay file (.aoe2record) of each game is copied next to it.
    """
    logs = LOGS
    raw = logs / 'raw'
    raw.mkdir(parents=True, exist_ok=True)
    sources = sorted((f for f in (user_dir() / 'profile').glob('*.xsdat') if is_our_log(f)), key=lambda f: f.stat().st_mtime)
    if not sources:
        print('No logs to collect')
    done = []
    for src in sources:
        stem = _nfc(src.stem)
        ints = logfile.read_ints(src)
        if logfile.first_header(ints):
            print(f'{src.name} starts in the middle of a game. That part is not collected; it is kept in logs/raw/')
        games = logfile.split_games(ints)
        have = [logfile.read_ints(f) for f in logs.glob(f'*_{stem}.xsdat')]
        games = [g for g in games if g not in have]  # skip games already collected
        end = src.stat().st_mtime
        # Replay files on the same map that started before the last write of this log and are not collected yet
        cands = []
        for rec in (user_dir() / 'savegame').glob('*.aoe2record'):
            stamp = record_stamp(rec)
            if stamp is None or rec.stat().st_birthtime > end or (logs / f'{stamp}_{stem}.aoe2record').exists():
                continue
            if record_map(rec) == stem:
                cands.append((stamp, rec))
        cands.sort()
        pairs = dict(zip(range(len(games) - 1, -1, -1), reversed(cands)))  # pair them from the newest
        now = time.strftime('%Y%m%d-%H%M%S')
        for k, ints in enumerate(games):
            minutes = logfile.duration_ms(ints) / 60000
            if k in pairs:
                stamp, rec = pairs[k]
                dst = logs / f'{stamp}_{stem}.xsdat'
                logfile.write_ints(dst, ints)
                shutil.copyfile(rec, dst.with_suffix('.aoe2record'))
                done.append(dst)
                print(f'Collected: {dst.name} ({minutes:.1f} min)')
            else:
                dst = logs / f'unpaired-{now}-{k + 1}_{stem}.xsdat'
                logfile.write_ints(dst, ints)
                print(f'No replay file to pair with: {dst.name} ({minutes:.1f} min)')
        shutil.move(src, raw / f'{now}_{src.name}')
        print(f'Moved away: {src.name} -> {raw / (now + "_" + src.name)} ({len(games)} games)')
    return done


def dump(path):
    """Print an outline of a log."""
    ints = logfile.read_ints(path)
    kinds, ticks, players, first_new = Counter(), [], {}, []
    used = 0
    for kind, num, args in logfile.records(ints):
        kinds[kind] += 1
        used += 1 + len(args)
        if kind == logfile.HEADER:
            print(f'version {args[0]}, players {args[1]}, map {args[2]}×{args[3]}')
        elif kind == logfile.TICK:
            ticks.append(args)
        elif kind == logfile.PLAYER:
            players[num] = dict(zip(logfile.PLAYER_FIELDS, args))
        elif kind == logfile.NEW and len(first_new) < 12:
            first_new.append((num, args))
    print(f'size {Path(path).stat().st_size} bytes, {len(ints)} integers ({used} readable)')
    print('records per kind: ' + ', '.join(f'{logfile.NAMES[k]} {n}' for k, n in sorted(kinds.items())))
    if ticks:
        print(f'ticks {len(ticks)}, time {ticks[0][0] / 1000:.0f}-{ticks[-1][0] / 1000:.0f} s, '
              f'objects tracked {ticks[0][1]}-{ticks[-1][1]}')
    for p, v in sorted(players.items()):
        print(f'player {p} (last record): {v}')
    for num, a in first_new:
        print(f'NEW number {num}: owner {a[0]} object {a[1]} class {a[2]} position ({a[3] / 4}, {a[4] / 4}, {a[5] / 4}) '
              f'hp {a[6]} target {a[7]}')


SUMMARY_FORMAT = 2  # format of the per-game summary (.json) next to each report


def _page(name, data):
    """A page template with the language tables and the data filled in."""
    from .i18n import page_script
    pkg = resources.files('aoe2_recap')
    blob = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    script = page_script() + '\n' + (pkg / 'i18n.js').read_text(encoding='utf-8')
    template = (pkg / name).read_text(encoding='utf-8')
    return template.replace('/*L10N*/', script).replace('/*DATA*/null', blob).replace('/*DATA*/[]', blob)


def build(log):
    """Make the report (HTML) of one game and its summary (JSON) for the list, in the reports folder."""
    from .analyze import analyze
    log = Path(log)
    data = analyze(log, log.with_suffix('.aoe2record'))
    out = OUT / f'{log.stem}.html'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(_page('report.html', data), encoding='utf-8')
    summary = {k: data[k] for k in ('started', 'map', 'duration', 'result', 'players')}
    used = {summary['map'], *(p['civ'] for p in data['players'])}
    summary['names'] = {lang: {k: v for k, v in table.items() if k in used} for lang, table in data['names'].items()}
    summary['page'], summary['format'] = out.name, SUMMARY_FORMAT
    out.with_suffix('.json').write_text(json.dumps(summary, ensure_ascii=False), encoding='utf-8')
    print(f'{log.name}: {data["duration"] / 60000:.1f} min, {len(data["buildings"])} buildings, '
          f'{len(data["tracks"])} units, {len(data["battles"])} battles -> {out}')
    return out


def build_index():
    """Make the list of games (index.html) from the summaries in the reports folder. Newest first."""
    out = OUT
    out.mkdir(parents=True, exist_ok=True)
    games = sorted((json.loads(f.read_text(encoding='utf-8')) for f in out.glob('2*.json')),
                   key=lambda g: g['page'], reverse=True)
    old = [g for g in games if g.get('format') != SUMMARY_FORMAT]
    if old:
        print(f'{len(old)} report(s) were made by an older version and are left out of the list. Run: aoe2-recap rebuild')
    games = [g for g in games if g.get('format') == SUMMARY_FORMAT and g['duration'] >= MIN_LISTED_MS]
    index = out / 'index.html'
    index.write_text(_page('index.html', games), encoding='utf-8')
    return index


CHECK_SECONDS = 5  # how long the logs are watched; the script writes every 3 seconds of game time
MAC = sys.platform == 'darwin'  # the only system where the running check (_game_running) is verified


def _watched_state():
    """Size and last write of our logs and of the replay files in the game folder. None when there is no log of ours.

    A file that cannot be read is left out, so one that stays unreadable is no change and one that vanishes is.
    """
    state, logs = {}, 0
    for f in sorted((user_dir() / 'profile').glob('*.xsdat')):
        try:
            if is_our_log(f):
                st = f.stat()
                state[f.name] = (st.st_size, st.st_mtime_ns)
                logs += 1
        except OSError:
            pass
    for f in sorted((user_dir() / 'savegame').glob('*.aoe2record')):
        try:
            st = f.stat()
            state[f.name] = (st.st_size, st.st_mtime_ns)
        except OSError:
            pass
    return state if logs else None


def game_in_progress():
    """Whether a game is being played now: a log or a replay file in the game folder changes while watched for CHECK_SECONDS.

    On macOS the first line printed says whether the app is running, and the watching is skipped, with False,
    when it is not. On other systems the running check is not verified, so it is neither printed nor relied on.
    The watching is also skipped, with False, when there is no log to collect.
    A file that vanishes while watched counts as a change.
    A paused game, or one stopped because the game window is in the background, writes nothing,
    so it is not seen as in progress.
    """
    if MAC:
        if not _game_running():
            print('Age of Empires II is not running')
            return False
        print('Age of Empires II is running')
    before = _watched_state()
    if before is None:
        return False
    print('Checking whether a game is in progress', end='', flush=True)
    for _ in range(CHECK_SECONDS):
        time.sleep(1)
        print('.', end='', flush=True)
        if _watched_state() != before:
            print()
            return True
    print()
    return False


def collect_and_build():
    """Collect the logs piled up in the game folder and build the report of each collected game that has none (ADR-0006).

    Nothing is collected while a game is in progress.
    A report that cannot be built is said in one line and the others are still built; it is tried again next time.
    Returns True when the collecting was done, False when it was skipped because a game is in progress.
    """
    if game_in_progress():
        print('Not collecting: a game is in progress. Run again after the game ends')
        return False
    check_mod()
    collect()
    for f in paired_logs():
        if (OUT / f'{f.stem}.html').exists() and (OUT / f'{f.stem}.json').exists():
            continue
        try:
            build(f)
        except Exception as e:  # one bad log or replay file must not keep the other games from the list
            print(f'Could not build the report of {f.name}: {type(e).__name__}: {e}')
    return True


def paired_logs():
    """The logs in logs/ that have their replay file. Oldest first."""
    return sorted(f for f in LOGS.glob('2*.xsdat') if f.with_suffix('.aoe2record').exists())


def main():
    ap = argparse.ArgumentParser(description='Record AoE2 DE games with an XS script and build post-game reports')
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('install', help='place the data mod that records games on standard maps (run again after every game update)')
    sub.add_parser('uninstall', help='remove the data mod (quit the game first)')
    sub.add_parser('paths', help='print the locations of the config, logs, reports and game folders')
    sub.add_parser('collect', help='collect the logs from the game folder, one per game, and build the reports and the list')
    p = sub.add_parser('dump', help='print an outline of a log')
    p.add_argument('file')
    p = sub.add_parser('view', help='collect the logs, build the reports, then open the list of games in the browser')
    p.add_argument('--no-open', action='store_true')
    sub.add_parser('rebuild', help='build the reports of all collected games and the list again')
    a = ap.parse_args()
    if a.cmd == 'install':
        install()
    elif a.cmd == 'uninstall':
        uninstall()
    elif a.cmd == 'paths':
        for label, path in (('config', CONFIG_FILE), ('logs', LOGS), ('reports', OUT), ('game', GAME),
                            ('game user folder', user_dir())):
            print(f'{label}: {path}')
    elif a.cmd == 'collect':
        if collect_and_build():
            print(f'List: {build_index()} (open it with: aoe2-recap view)')
    elif a.cmd == 'view':
        with contextlib.redirect_stdout(sys.stderr):
            collect_and_build()
            index = build_index()
        print(index)
        if not a.no_open:
            webbrowser.open(index.as_uri())
    elif a.cmd == 'rebuild':
        for f in paired_logs():
            build(f)
        print(f'List: {build_index()}')
    elif a.cmd == 'dump':
        dump(a.file)
