"""Measures of each player's power over the time of a game, for the power panel of the report.

The values are estimates from what the log holds. The page turns them into shares (a player's value over the sum of
all players); territory, the seventh measure, is counted by the page itself.
"""

import json
from bisect import bisect_right
from functools import lru_cache
from importlib import resources

STEP_MS = 30_000        # one value every 30 seconds of game time
OFFENSE_MS = 300_000    # offense looks back 5 minutes
HP_WEIGHT = 0.2         # hit points move the value of a unit by this share at most
UNKNOWN_COST = 100      # a unit the cost table does not know

CIVILIAN = {4, 21, 19, 2}  # classes: villagers, fishing ships, trade carts, trade cogs
VILLAGER, FISHING_SHIP = 4, 21
GATHERING = {'Farmer', 'Lumberjack', 'Gold Miner', 'Stone Miner', 'Forager', 'Shepherd', 'Hunter', 'Fisherman'}
RESOURCES = ('food', 'wood', 'gold', 'stone')
# The unit that stands for a production building: an object number of the cost table, or a cost (food, wood, gold, stone).
# A castle trains a different unit for every civilization, so it has a fixed cost
MILITARY_MAKERS = {'Barracks': 74, 'Archery Range': 4, 'Stable': 448, 'Siege Workshop': 1258, 'Castle': (60, 0, 60, 0),
                   'Monastery': 125, 'Dock': 539}
CIVIL_MAKERS = {'Town Center': 83, 'Dock': 13, 'Market': 128}


@lru_cache(maxsize=1)
def costs():
    """The cost of a unit by object number: {number: (food, wood, gold, stone)}."""
    table = json.loads((resources.files('aoe2_recap') / 'costs.json').read_text(encoding='utf-8'))['units']
    return {int(k): tuple(v) for k, v in table.items()}


def times(duration):
    """The moments the measures are worked out for: every STEP_MS, and the end of the game."""
    out = list(range(0, duration + 1, STEP_MS))
    return out if out[-1] == duration else out + [duration]


def _last(steps, t, default):
    """The value of the last (time, value) of steps at or before t."""
    k = bisect_right(steps, t, key=lambda e: e[0])
    return steps[k - 1][1] if k else default


def capacity(stock, unit_costs):
    """How many of the units can be started now: cheapest first, each one taking its cost from the stock.

    stock and every entry of unit_costs are (food, wood, gold, stone); unit_costs has one entry per production building.
    """
    left, made = list(stock), 0
    for cost in sorted(unit_costs, key=lambda c: (sum(c), c)):
        if all(have >= need for have, need in zip(left, cost)):
            left = [have - need for have, need in zip(left, cost)]
            made += 1
    return made


def _unit_cost(u, table):
    """The summed cost of a unit: that of its first object number the table knows (an upgrade keeps the cost of its line)."""
    for obj in [u['obj']] + [o for _, o in u['objs']]:
        if obj in table:
            return sum(table[obj])
    return UNKNOWN_COST


def _maker_costs(makers, table):
    return {name: (table.get(unit, (UNKNOWN_COST, 0, 0, 0)) if isinstance(unit, int) else unit) for name, unit in makers.items()}


def measure(units, buildings, plog, known, duration, names, defeated=None):
    """The measures of every player in known at each moment of times(duration).

    units: the log records of the units of the report (p, obj, cls, t0, gone, hp, tgt, objs, own, max).
    buildings: the building rows of the report ([t0, player, name, x, y, kind, gone, by, how, done, hurt]).
    plog: the player records, {player: [(t, values)]}. names: object number (text) -> English name.
    defeated: {player: time of defeat}. From then on the player's stock counts 0, and so does what it could pay for:
    the log goes on writing the resources a defeated player had left.
    Returns {'step': STEP_MS, measure: {player (text): [value per moment]}} for the measures army, stock, gather,
    mil, civ and offense.
    """
    ts = times(duration)
    # The log needs some seconds to hold everything once (the first player records come after about 18 seconds),
    # so the first moment is read at the first player record: the panel is not empty at 0:00
    firsts = [rows[0][0] for rows in plog.values() if rows]
    read_at = [min([STEP_MS, duration] + firsts) if firsts else 0] + ts[1:]
    table = costs()
    out = {m: {str(p): [0] * len(ts) for p in sorted(known)} for m in ('army', 'stock', 'gather', 'mil', 'civ', 'offense')}

    for u in units:
        civilian = u['cls'] in CIVILIAN
        if civilian and u['cls'] not in (VILLAGER, FISHING_SHIP):
            continue
        cost = 0 if civilian else _unit_cost(u, table)
        full = max([h for _, h in u['hp']] + [h for _, h in u['max']])
        for k in range(bisect_right(read_at, u['t0'] - 1), len(ts)):
            t = read_at[k]
            if u['gone'] is not None and u['gone'] <= t:
                break
            owner = str(_last(u['own'], t, u['p']))
            if owner not in out['army']:
                continue
            if civilian:
                job = names.get(str(_last(u['objs'], t, u['obj'])))
                if _last(u['tgt'], t, -1) > 0 and (u['cls'] == FISHING_SHIP or job in GATHERING):
                    out['gather'][owner][k] += 1
            else:
                hp = _last(u['hp'], t, 0)
                if hp > 0 and full > 0:
                    out['army'][owner][k] += cost * (1 - HP_WEIGHT + HP_WEIGHT * min(1, hp / full))
    for values in out['army'].values():
        values[:] = [round(v) for v in values]

    makers = {'mil': _maker_costs(MILITARY_MAKERS, table), 'civ': _maker_costs(CIVIL_MAKERS, table)}
    for p in sorted(known):
        rows = plog.get(p, [])
        standing = [(b[9], b[6], b[2]) for b in buildings if b[1] == p and (b[2] in MILITARY_MAKERS or b[2] in CIVIL_MAKERS)]
        for k, t in enumerate(read_at):
            now = _last(rows, t, {})
            # the defeat that ends a game can be noted a moment after the last record of the log
            out_of_game = p in (defeated or {}) and t >= min(defeated[p], duration)
            stock = tuple(0 if out_of_game else now.get(r, 0) for r in RESOURCES)
            out['stock'][str(p)][k] = sum(stock)
            before = _last(rows, t - OFFENSE_MS, {})
            out['offense'][str(p)][k] = max(0, sum(now.get(c, 0) - before.get(c, 0) for c in ('kills', 'razings')))
            there = [name for done, gone, name in standing if done <= t and (gone is None or gone > t)]
            for m, by_name in makers.items():
                out[m][str(p)][k] = capacity(stock, [by_name[name] for name in there if name in by_name])
    return dict(step=STEP_MS, **out)
