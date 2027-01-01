"""Build the report data from the XS log (.xsdat) and the head of its replay file (.aoe2record).

Unit positions, hit points, targets and removal times are measured values from the XS log.
Terrain, forests, resources, player names and civilizations come from the head of the replay file.

The data carries no display text. Names are keys (English names, or "#<number>" for objects the
name table does not know) and `names` maps them to each language of the language files.
"""

import json
import re
from bisect import bisect_right
from collections import Counter, defaultdict
from importlib import resources
from pathlib import Path

from . import logfile as L
from .i18n import game_folders
from .names import translate, tree, tree_name, unit_slot
from .power import measure
from .reader import read_body, read_header

COLORS = ['#3b82f6', '#ef4444', '#22c55e', '#eab308', '#14b8a6', '#a855f7', '#9ca3af', '#f97316']
TERRITORY_RADIUS = 7
BUCKET_MS = 10_000
TC_PARTS = {618, 619, 620, 1649, 890}
RESOURCE_KINDS = {'Gold Mine': 'gold', 'Stone Mine': 'stone', 'Forage Bush': 'food', 'Deer': 'food',
                  'Wild Boar': 'food', 'Pig': 'food', 'Sheep': 'food', 'Relic': 'relic'}
BATTLE_GAP_MS = 90_000
BATTLE_DIST = 16
BATTLE_MIN = 6
BIG_BUILDINGS = {'Town Center': 't', 'Castle': 'c', 'Wonder': 'b'}
AGES = 4
VILLAGER = '@villager'  # the page shows this key with the text of the language file

# How each class (value of xsGetUnitClass - 900) is treated
IGNORE = {30, 11, 14, 58, 1, 15, 16, 5, 7, 8, 9, 10, 29, 31, 38, 42, 48, 61, 63, 65}  # flags, miscellaneous, terrain, livestock, resources, ...
BUILDING = {3, 49, 27, 39, 52, 60}  # buildings, farms, walls, gates, towers, other buildings
WALL = {27, 39}
SHAPE = {4: 'v', 21: 'v', 19: 'v', 2: 'v', 20: 'n', 22: 'n', 53: 'n',
         12: 'h', 47: 'h', 24: 'h', 56: 'h', 57: 'h', 23: 'a',
         0: 'a', 36: 'a', 44: 'a', 26: 'a',
         13: 'g', 51: 'g', 54: 'g', 55: 'g', 35: 'g',
         18: 'm', 43: 'm', 17: 'm',
         6: 'i', 45: 'i', 46: 'i', 50: 'i', 28: 'i', 25: 'i', 59: 'i'}


def _full_hp(things):
    """Per (player, object): the highest hit points seen so far on buildings of that kind. Used as the full value at completion."""
    samples = defaultdict(list)
    for u in things.values():
        if u['cls'] in BUILDING:
            samples[u['p'], u['obj']] += u['hp']
    out = {}
    for key, pts in samples.items():
        steps, top = [], 0
        for t, h in sorted(pts):
            if h > top:
                top = h
                steps.append((t, h))
        out[key] = steps
    return out


def _build_state(hp, gone, steps):
    """From a building's hit point history: (time of completion, damaged spans [start, end, ...]).

    Full hit points are the highest value seen so far on the same player's buildings of the same kind
    (it rises with ages and research). Completion is the first time the building reaches full.
    A building built under attack may never reach full: then the point where the hit points stop
    changing for more than 30 seconds counts as completion, and the building is damaged from there.
    """
    def full(t):
        k = bisect_right(steps, (t, 10 ** 9))
        return steps[k - 1][1] if k else 0

    k = 0
    # Under construction until it reaches full, or while it still rises after that (the first building of its kind)
    while k + 1 < len(hp) and (hp[k][1] <= 1 or hp[k + 1][0] - hp[k][0] <= 30_000) and (hp[k][1] < full(hp[k][0]) or hp[k + 1][1] > hp[k][1]):
        k += 1
    if hp[k][1] <= 1:  # only the foundation was placed; gone before construction started
        return 10 ** 9, []
    done, hurt, since = hp[k][0], [], None
    series = hp[k:] + [(t, None) for t, _ in steps if t > done]  # look again at the times the full value rose
    last = hp[k][1]
    for t, h in sorted(series, key=lambda e: e[0]):
        last = h if h is not None else last
        if last < full(t):
            if since is None:
                since = t
        elif since is not None:
            if t - since > 6_000:  # a few seconds of lag after an age-up or research is not damage
                hurt += [since, t]
            since = None
    # Reaching full within a minute after the assumed completion is still construction (it was interrupted)
    if hurt and hurt[0] == done and hurt[1] - done <= 60_000:
        done, hurt = hurt[1], hurt[2:]
    if since is not None:
        hurt += [since, gone if gone is not None else 10 ** 9]
    return done, hurt


def _dataset():
    return json.loads((resources.files('aocref') / 'data' / 'datasets' / '100.json').read_text())


def _text(b):
    return b.decode('utf-8', 'replace') if isinstance(b, bytes) else str(b)


def _players(header):
    by_number = {p['number']: p for p in header['players']}
    out = []
    for de in header['de']['players']:
        n = de['number']
        if n < 1 or n not in by_number:
            continue
        pos = by_number[n].get('position') or {}
        out.append(dict(
            n=n, name=_text(de['name']) or _text(de['ai_name']) or f'Player {n}', ai=de['type'] != 2,
            color=COLORS[de['color_id'] % len(COLORS)] if de['color_id'] >= 0 else '#888',
            civ_id=de['civilization_id'], x=pos.get('x'), y=pos.get('y'),
            # team_id 2 and up is a team (2 is team 1). 1 and below is no team: each player is a side of their own
            team=de.get('team_id', 1) - 1 if de.get('team_id', 1) > 1 else 100 + n))
    sizes = Counter(p['team'] for p in out)
    for p in out:  # show a team number only when some side has two or more players
        p['team_no'] = p['team'] if max(sizes.values(), default=1) > 1 and p['team'] < 100 else 0
    return sorted(out, key=lambda p: (p['team'], p['n']))


def _clusters(hostile):
    """Group attacks (t, attacker, defender, x, y, weight, unit numbers) into battles by closeness in place and time.

    The direction of an attack does not split a battle: an exchange at one place is one battle.
    a is the side that struck first, d is its opponent.
    """
    open_, done = [], []
    for t, a, d, x, y, w, ids in hostile:
        hit = None
        for c in open_:
            if t - c['t1'] <= BATTLE_GAP_MS and abs(c['x'] - x) + abs(c['y'] - y) <= BATTLE_DIST * 1.5:
                hit = c
                break
        if hit is None:
            hit = dict(a=a, d=d, t0=t, t1=t, x=x, y=y, n=0, sx=0.0, sy=0.0, ids=set(), by=Counter())
            open_.append(hit)
        hit['n'] += w
        hit['by'][a] += w
        hit['by'][d] += 0
        hit['ids'].update(ids)
        hit['sx'] += x * w
        hit['sy'] += y * w
        hit['x'], hit['y'], hit['t1'] = hit['sx'] / hit['n'], hit['sy'] / hit['n'], t
        still = []
        for c in open_:
            (still if t - c['t1'] <= BATTLE_GAP_MS else done).append(c)
        open_ = still
    done += open_
    out = [dict(a=c['a'], d=c['d'], t0=c['t0'], t1=c['t1'], x=round(c['x'], 1), y=round(c['y'], 1), n=c['n'],
                ids=c['ids'], by=dict(c['by'])) for c in done if c['n'] >= BATTLE_MIN]
    return sorted(out, key=lambda c: c['t0'])


PLAYER_MARK = re.compile(r'<player_id,(\d+),')


def _defeats(body, plog, known):
    """The time each defeated player left the game: {player: t}. Only players in known are returned.

    A defeat shows in three places, and the earliest time of a player is kept:
    - a RESIGN action in the replay file (a resignation);
    - the alive flag of the player records in the log: 1 at some time, then 0 up to the last record. The defeat of
      the last player ends the game and never reaches the log, so the log alone is not enough;
    - a chat line in the replay file that starts with the player mark. The game announces a conquered player and
      a resignation this way; the words after the mark depend on the game's language and are not read. Other lines
      that name a player (age-ups, attack warnings) have something before the mark, but the game may have more
      announcements of this shape. So a chat line counts only when the log agrees: it showed the player alive
      before the line and never after it.

    body is what reader.read_body yields, plog the player records of read_log.
    """
    found = {}

    def note(p, t):
        if p in known and t < found.get(p, t + 1):
            found[p] = t

    first_alive, last_alive = {}, {}
    for p, rows in plog.items():
        gone = None
        for t, v in rows:
            if v.get('alive'):
                first_alive.setdefault(p, t)
                last_alive[p] = t
                gone = None
            elif gone is None:
                gone = t
        if p in last_alive and gone is not None:
            note(p, gone)
    for t, kind, payload in body:
        if kind == 'action' and payload[0].name == 'RESIGN':
            note(payload[1].get('player_id'), t)
        elif kind == 'chat':
            m = PLAYER_MARK.match(payload)
            if m and first_alive.get(int(m[1]), t + 1) <= t and last_alive[int(m[1])] <= t:
                note(int(m[1]), t)
    return found


def _result(players, defeated):
    """The result for the human player: 'loss', 'win' (every player of another team is defeated) or 'none'."""
    humans = [p for p in players if not p['ai']]
    if not humans:
        return 'none'
    if humans[0]['n'] in defeated:
        return 'loss'
    foes = [p for p in players if p['team'] != humans[0]['team']]
    return 'win' if foes and all(p['n'] in defeated for p in foes) else 'none'


def read_log(path):
    """Read a log: (header, history per object, player records, attacks, end time)."""
    head = None
    things = {}  # object number -> dict
    players = defaultdict(list)  # player -> [(t, dict of values)]
    attacks = []  # (t, attacker number, target number)
    t = 0
    for kind, num, a in L.records(L.read_ints(path)):
        if kind == L.HEADER:
            head = dict(version=a[0], players=a[1], width=a[2], height=a[3])
        elif kind == L.TICK:
            t = a[0]
        elif kind == L.PLAYER:
            players[num].append((t, dict(zip(L.PLAYER_FIELDS, a))))
        elif kind == L.NEW:
            things[num] = dict(p=a[0], obj=a[1], cls=a[2] - 900 if a[2] >= 900 else a[2], t0=t, gone=None,
                               pts=[(t, a[3] / 4, a[4] / 4)], hp=[(t, a[6])], tgt=[(t, a[7])], objs=[], own=[], max=[])
            if a[7] > 0:
                attacks.append((t, num, a[7]))
        elif num in things:
            u = things[num]
            if kind == L.POS:
                x, y, _z = L.unpack_pos(a[0])
                u['pts'].append((t, x, y))
            elif kind == L.GONE:
                u['gone'] = t
            elif kind == L.HP:
                u['hp'].append((t, a[0]))
            elif kind == L.TARGET:
                u['tgt'].append((t, a[0]))
                if a[0] > 0:
                    attacks.append((t, num, a[0]))
            elif kind == L.OBJECT:
                u['objs'].append((t, a[0]))
            elif kind == L.OWNER:
                u['own'].append((t, a[0]))
            elif kind == L.MAXHP:
                u['max'].append((t, a[0]))
    return head, things, players, attacks, t


def _pos_at(pts, t):
    last = pts[0]
    for p in pts:
        if p[0] > t:
            break
        last = p
    return last[1], last[2]


def _flat(pts, step_ms):
    """Positions as [t, x, y, ...]. After a pause, a point at the old position is added just before the move."""
    out = []
    for i, (t, x, y) in enumerate(pts):
        if i and t - pts[i - 1][0] > step_ms * 1.5:
            out += [t - step_ms, pts[i - 1][1], pts[i - 1][2]]
        out += [t, x, y]
    return out


def analyze(log_path, record_path):
    ds = _dataset()
    names = ds['objects']
    header = read_header(record_path)
    dim = header['map']['dimension']
    players = _players(header)
    folders = game_folders()
    local = {lang: {} for lang in folders}  # language -> {key: name}. Only entries that differ from the key

    def name_key(key, in_folder=None):
        """Register the names of a key for every language and return the key."""
        for lang, folder in folders.items():
            text = in_folder(folder) if in_folder else translate(key, folder)
            if text and text != key:
                local[lang].setdefault(key, text)
        return key

    for p in players:
        p['civ'] = name_key(ds['civilizations'].get(str(p['civ_id']), {}).get('name', f"civ {p['civ_id']}"))
    known = {p['n'] for p in players}
    team = {p['n']: p['team'] for p in players}
    pname = {p['n']: p['name'] for p in players}

    palette, tiles, index = [], [], {}
    for terrain, _elev in header['map']['tiles']:
        color = ds['terrain'].get(str(terrain), {}).get('colors', {}).get('level', '#555555')
        if color not in index:
            index[color] = len(palette)
            palette.append(color)
        tiles.append(index[color])
    trees, resources_ = [], []
    for hp in header['players']:
        if hp['number'] == 0:
            for o in hp['objects']:
                name = names.get(str(o['object_id']), '')
                x, y = o['position']['x'], o['position']['y']
                if name.startswith('Tree'):
                    trees.append([round(x), round(y)])
                elif name in RESOURCE_KINDS:
                    resources_.append([round(x, 1), round(y, 1), RESOURCE_KINDS[name]])

    head, things, plog, attacks, duration = read_log(log_path)
    ticks = sorted({t for u in things.values() for t, _, _ in u['pts'][:1]})
    step_ms = 3000

    def owner_of(i):
        return things[i]['p'] if i in things else None

    # Who was targeting what: target number -> [(start, end, attacker number)]
    aimed = defaultdict(list)
    for i, u in things.items():
        for k, (t, target) in enumerate(u['tgt']):
            if target > 0:
                end = u['tgt'][k + 1][0] if k + 1 < len(u['tgt']) else (u['gone'] or duration)
                aimed[target].append((t, end, i))

    def killer(i):
        """The most common owner among the enemies targeting a removed object just before (within 15 seconds). 0 when none."""
        u = things[i]
        c = Counter(things[a]['p'] for s, e, a in aimed.get(i, ())
                    if team.get(things[a]['p'], -1) != team.get(u['p'], -2) and s <= u['gone'] and e >= u['gone'] - 15_000)
        return c.most_common(1)[0][0] if c else 0

    # A building under construction and the finished one have different numbers. Same owner, same place,
    # and removal time equal to appearance time: join them into one
    by_spot = {(u['p'], u['pts'][0][1], u['pts'][0][2], u['t0']): i for i, u in things.items() if u['cls'] in BUILDING}
    merged = set()
    for i, u in sorted(things.items(), key=lambda kv: (kv[1]['t0'], kv[0])):
        if u['cls'] not in BUILDING or i in merged:
            continue
        while u['gone'] is not None:
            j = by_spot.get((u['p'], u['pts'][0][1], u['pts'][0][2], u['gone']))
            if j is None or j == i:
                break
            v = things[j]
            merged.add(j)
            u['hp'] += v['hp']
            u['max'] += v['max']
            u['gone'] = v['gone']
            u['obj'] = v['obj']
            aimed[i] += aimed.pop(j, [])

    buildings, tracks, unit_log, events, fallen, listed = [], [], [], [], [], []
    full_hp = _full_hp(things)
    unit_order, building_order = {}, {}
    for i, u in sorted(things.items(), key=lambda kv: (kv[1]['t0'], kv[0])):
        if u['p'] not in known or u['cls'] in IGNORE or u['obj'] in TC_PARTS or i in merged:
            continue
        en = names.get(str(u['obj']), f"#{u['obj']}")
        x, y = u['pts'][0][1], u['pts'][0][2]
        # Numbers missing from the (older) name table take their name from the game's tech tree
        is_building = u['cls'] in BUILDING
        nameless = en.startswith('#') and not tree_name(u['obj'], is_building, 'en')
        key = name_key(en, (lambda f, o=u['obj'], b=is_building: tree_name(o, b, f)) if en.startswith('#') else None)
        if is_building:
            # An object with no name and only 1 hit point is an invisible helper the game places (e.g. 2718)
            if nameless and max(h for _, h in u['hp']) <= 1:
                continue
            kind = 'w' if u['cls'] in WALL else BIG_BUILDINGS.get(en, '')
            # Since log version 4 the maximum hit points are measured. When they look wrong (below the seen
            # hit points) and in older logs, estimate them from buildings of the same kind
            steps = sorted(u['max'])
            if not steps or max(v for _, v in steps) < max(h for _, h in u['hp']):
                steps = full_hp[u['p'], u['obj']]
            done, hurt = _build_state(u['hp'], u['gone'], steps)
            if en in ('Farm', 'Fish Trap'):  # hit points of farms and fish traps move with reseeding and exhaustion: no damage shown
                hurt = []
            gone, by, how = u['gone'], 0, ''
            if gone is not None:
                by = killer(i)
                # Farms disappear when used up. With no enemy targeting it: demolished, or used up
                how = 'x' if by else ('r' if en in ('Farm', 'Fish Trap') or u['cls'] in WALL else 'd')
                if how == 'x' and kind in ('t', 'c', 'b'):
                    events.append([gone, 'lost', u['p'], name_key(en), by if by in pname else 0])
            buildings.append([u['t0'], u['p'], key, x, y, kind, gone, by, how, done, hurt])
            building_order.setdefault(key, tree()[1].get(u['obj'], (0, 9999))[1])
        else:
            shape = SHAPE.get(u['cls'])
            if shape is None:
                continue
            label = VILLAGER if u['cls'] == 4 else key
            unit_order.setdefault(label, [0, 0] if u['cls'] == 4 else unit_slot(u['obj'], shape))
            by = killer(i) if u['gone'] is not None else 0
            tracks.append([u['p'], _flat(u['pts'], step_ms), u['gone'], shape, label, by, i])
            fallen.append((u['gone'], u['p'], *u['pts'][-1][1:], label, by))
            unit_log.append([u['t0'], u['p'], label, 1, u['gone']])
            listed.append(u)

    unit_log.sort(key=lambda e: e[0])
    buildings.sort(key=lambda e: e[0])
    for p in players:  # the player's name is drawn at their first town center
        tc = next((b for b in buildings if b[1] == p['n'] and b[5] == 't'), None)
        if tc:
            p['x'], p['y'] = tc[3], tc[4]

    # Attacks: the moment a unit starts targeting an enemy object, at the attacker's position
    hostile, orders = [], Counter()
    per_min = defaultdict(lambda: defaultdict(Counter))
    for t, a, target in sorted(attacks):
        pa, pd = owner_of(a), owner_of(target)
        if pa in known and pd in known and team[pa] != team[pd] and things[a]['cls'] not in IGNORE:
            x, y = _pos_at(things[a]['pts'], t)
            hostile.append((t, pa, pd, x, y, 1, [a]))
            orders[(t // BUCKET_MS, pa, round(x), round(y), 1)] += 1
            per_min['hostile'][pa][t // 60_000] += 1
    track_of = {tr[6]: tr for tr in tracks}
    battles = _clusters(hostile)
    for b in battles:
        ids, by = b.pop('ids'), b.pop('by')
        # Per side: the units that attacked, and the units killed by an enemy within the place and time
        # of the battle (including villagers and others that did not attack)
        sides = {p: dict(p=p, n=n, units=Counter(), lost=Counter()) for p, n in by.items()}
        for k in ids:
            if k in track_of:
                sides[track_of[k][0]]['units'][track_of[k][4]] += 1
        for gone, p, x, y, label, killed_by in fallen:
            if gone is not None and killed_by and b['t0'] <= gone <= b['t1'] + 30_000 \
                    and abs(b['x'] - x) + abs(b['y'] - y) <= BATTLE_DIST * 2:
                sides.setdefault(p, dict(p=p, n=0, units=Counter(), lost=Counter()))['lost'][label] += 1
        b['sides'] = [dict(p=v['p'], n=v['n'], units=[list(e) for e in v['units'].most_common()],
                           lost=[list(e) for e in v['lost'].most_common()])
                      for v in sorted(sides.values(), key=lambda v: (v['p'] != b['a'], -v['n']))
                      if v['n'] or v['lost'] or v['p'] == b['d']]

    # Player records: ages, defeats, resources over time, who killed whom
    minutes = duration // 60_000 + 1
    series = {m: {str(p): [0] * minutes for p in known}
              for m in ('food', 'wood', 'gold', 'stone', 'pop', 'military', 'kills', 'razings', 'hostile')}
    kill_log, raze_log = [], []
    for p, rows in plog.items():
        if p not in known:
            continue
        prev = None
        for t, v in rows:
            m = min(minutes - 1, t // 60_000)
            for key in ('food', 'wood', 'gold', 'stone', 'pop', 'military', 'kills', 'razings'):
                for k in range(m, minutes):
                    series[key][str(p)][k] = v[key]
            if prev is not None:
                if v['age'] > prev['age'] and 0 <= v['age'] < AGES:
                    events.append([t, 'age', p, v['age']])
            for k in range(1, 9):
                if k in known and (prev is None or v[f'kills_p{k}'] != prev[f'kills_p{k}']):
                    kill_log.append([t, p, k, v[f'kills_p{k}']])
                if k in known and (prev is None or v[f'razings_p{k}'] != prev[f'razings_p{k}']):
                    raze_log.append([t, p, k, v[f'razings_p{k}']])
            prev = v
    for p, by_min in per_min['hostile'].items():
        for m, n in by_min.items():
            series['hostile'][str(p)][min(minutes - 1, m)] = n
    resigned = _defeats(read_body(record_path), plog, known)
    for p, t in resigned.items():
        events.append([min(t, duration), 'resign', p])
    events.sort(key=lambda e: e[0])
    kill_log.sort()
    raze_log.sort()
    for tr in tracks:
        tr.pop()

    # Summary for the list of games
    stamp = Path(log_path).name[:15]
    started = f'{stamp[:4]}-{stamp[4:6]}-{stamp[6:8]} {stamp[9:11]}:{stamp[11:13]}' if stamp[:8].isdigit() else stamp
    last = {p: rows[-1][1] for p, rows in plog.items() if rows}
    for p in players:
        v = last.get(p['n'], {})
        p['alive'] = p['n'] not in resigned
        p['kills'], p['razings'] = v.get('kills', 0), v.get('razings', 0)
        p['lost'], p['razed'] = v.get('killed', 0), v.get('razed', 0)
    result = _result(players, resigned)

    return dict(
        file=Path(log_path).name, record=Path(record_path).name, started=started, result=result, duration=duration, error=None, dim=dim,
        map=name_key(ds['maps'].get(str(header['de']['rms_map_id']), Path(log_path).stem.split('_', 1)[-1].removeprefix('LOG_'))),
        speed=header['de']['speed'], save_version=header['save_version'], players=players,
        palette=palette, tiles=tiles, trees=trees, resources=resources_, buildings=buildings, walls=[],
        orders=[list(k) + [v] for k, v in sorted(orders.items())], bucket_ms=BUCKET_MS, radius=TERRITORY_RADIUS,
        tracks=tracks, battles=battles, events=events, series=series, unit_log=unit_log,
        kill_log=kill_log, raze_log=raze_log, power=measure(listed, buildings, plog, known, duration, names, resigned),
        unit_order=unit_order, building_order=building_order, names=local,
    )
