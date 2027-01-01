import pytest

from aoe2_recap import power

NAMES = {'4': 'Archer', '38': 'Knight', '83': 'Villager', '259': 'Farmer', '123': 'Lumberjack', '118': 'Builder', '156': 'Repairer',
         '13': 'Fishing Ship', '9999': 'Mystery'}
MIN = 60_000


def _unit(p=1, obj=38, cls=12, t0=0, gone=None, hp=100, tgt=-1, **more):
    """A unit record as read_log() keeps it. cls: 12 cavalry, 0 archer, 4 villager, 21 fishing ship."""
    u = dict(p=p, obj=obj, cls=cls, t0=t0, gone=gone, hp=[(t0, hp)], tgt=[(t0, tgt)], objs=[], own=[], max=[])
    u.update(more)
    return u


def _building(name, p=1, t0=0, done=0, gone=None):
    """A building row of the report: [t0, player, name, x, y, kind, gone, by, how, done, hurt]."""
    return [t0, p, name, 10, 10, '', gone, 0, '', done, []]


def _record(t, **values):
    row = dict(food=0, wood=0, gold=0, stone=0, kills=0, razings=0)
    row.update(values)
    return t, row


def _measure(units=(), buildings=(), plog=None, duration=MIN):
    return power.measure(list(units), list(buildings), plog or {}, {1, 2}, duration, NAMES)


def test_costs_knows_the_standard_units():
    """QA06 AC-1-2: the table shipped with the tool gives food, wood, gold and stone per object number."""
    table = power.costs()

    assert table[4] == (0, 25, 45, 0) and table[38] == (60, 0, 75, 0) and table[83] == (50, 0, 0, 0)


@pytest.mark.parametrize('duration, expected', [(60_000, [0, 30_000, 60_000]), (70_000, [0, 30_000, 60_000, 70_000]), (0, [0])])
def test_times_are_every_30_seconds_and_the_end(duration, expected):
    """QA06 US-1: one value every 30 seconds, and one more at the end of the game."""
    assert power.times(duration) == expected


def test_army_is_the_cost_of_the_military_units_alive(mocker):
    """QA06 AC-1-2: a knight (135) and an archer (70) at full hit points; players without units are 0."""
    got = _measure([_unit(obj=38), _unit(obj=4, cls=0, hp=30)])

    assert got['army'] == {'1': [205, 205, 205], '2': [0, 0, 0]}


def test_army_moves_with_hit_points_by_20_percent_at_most():
    """QA06 AC-1-2: full hit points count the whole cost, half 90%, almost none 80%."""
    knight = _unit(obj=38, hp=100, max=[(0, 100)])
    knight['hp'] += [(30_000, 50), (60_000, 1)]

    assert _measure([knight])['army']['1'] == [135, 122, 108]


def test_army_takes_the_full_hit_points_from_the_highest_seen_when_none_was_measured():
    """QA06 AC-1-2: an older log has no measured maximum."""
    knight = _unit(obj=38, hp=100)
    knight['hp'].append((30_000, 50))

    assert _measure([knight])['army']['1'][1] == 122


def test_army_counts_a_unit_only_while_it_is_there():
    """QA06 AC-1-2: not before it appears, not from the moment it is gone, not with no hit points left."""
    late, fallen, dying = _unit(t0=30_000), _unit(gone=30_000), _unit()
    dying['hp'].append((60_000, 0))

    assert _measure([late])['army']['1'] == [0, 135, 135]
    assert _measure([fallen])['army']['1'] == [135, 0, 0]
    assert _measure([dying])['army']['1'] == [135, 135, 0]


def test_army_leaves_out_villagers_fishing_ships_and_trade_units():
    """QA06 AC-1-2: civilian units are not military."""
    got = _measure([_unit(obj=83, cls=4), _unit(obj=13, cls=21), _unit(obj=128, cls=19)])

    assert got['army']['1'] == [0, 0, 0]


def test_army_counts_an_unknown_unit_as_100():
    """QA06 AC-1-2: a unit the table does not know still counts."""
    assert _measure([_unit(obj=9999)])['army']['1'] == [100, 100, 100]


def test_army_keeps_the_cost_of_the_line_after_an_upgrade():
    """QA06 AC-1-2: the cost is that of the first object number the table knows."""
    upgraded = _unit(obj=38, objs=[(30_000, 9999)])
    from_unknown = _unit(obj=9999, objs=[(30_000, 4)])

    assert _measure([upgraded])['army']['1'] == [135, 135, 135]
    assert _measure([from_unknown])['army']['1'] == [70, 70, 70]


def test_army_counts_a_converted_unit_for_its_new_owner():
    """QA06 AC-1-2: from the conversion on the unit is the other player's; a unit of an unknown owner is nobody's."""
    got = _measure([_unit(own=[(30_000, 2)]), _unit(own=[(60_000, 7)])])

    assert got['army'] == {'1': [270, 135, 0], '2': [0, 135, 135]}


def test_gatherers_are_villagers_at_a_gathering_job_with_a_target():
    """QA06 AC-1-3: a farmer and a lumberjack at work count; an idle one, a builder and a repairer do not."""
    units = [_unit(obj=259, cls=4, tgt=500), _unit(obj=123, cls=4, tgt=600), _unit(obj=123, cls=4, tgt=-1),
             _unit(obj=83, cls=4, tgt=-1), _unit(obj=118, cls=4, tgt=700), _unit(obj=156, cls=4, tgt=700)]

    assert _measure(units)['gather']['1'] == [2, 2, 2]


def test_gatherers_follow_the_job_and_the_target_of_the_moment():
    """QA06 AC-1-3: a villager who starts farming counts from then, and stops counting when the target is gone."""
    villager = _unit(obj=83, cls=4, objs=[(30_000, 259)])
    villager['tgt'] += [(30_000, 500), (60_000, -1)]

    assert _measure([villager])['gather']['1'] == [0, 1, 0]


def test_gatherers_include_fishing_ships_that_have_a_target():
    """QA06 AC-1-3: a fishing ship at a fish counts, one without a target does not; warships never do."""
    units = [_unit(obj=13, cls=21, tgt=500), _unit(obj=13, cls=21), _unit(obj=539, cls=22, tgt=500)]

    assert _measure(units)['gather']['1'] == [1, 1, 1]


def test_stock_is_the_sum_of_the_four_resources_of_the_last_record():
    """QA06 AC-1-3: food + wood + gold + stone of the last record at or before the moment."""
    plog = {1: [_record(0, food=100, wood=50, gold=30, stone=20), _record(50_000, food=10)]}

    assert _measure(plog=plog)['stock'] == {'1': [200, 200, 10], '2': [0, 0, 0]}


def test_the_first_moment_is_read_at_the_first_player_record():
    """QA06 AC-1-8: the log holds nothing at 0:00, so the first value is what the first records show."""
    plog = {1: [_record(18_000, food=200)], 2: [_record(18_000, food=200)]}
    got = _measure([_unit(t0=1_000), _unit(t0=20_000)], [_building('Town Center', t0=1_000, done=1_000)], plog)

    assert got['stock']['1'] == [200, 200, 200] and got['army']['1'] == [135, 270, 270] and got['civ']['1'] == [1, 1, 1]


@pytest.mark.parametrize('stock, expected', [((180, 0, 60, 0), 3), ((6000, 0, 2000, 0), 4), ((0, 0, 0, 0), 0), ((59, 0, 500, 0), 0)])
def test_capacity_is_limited_by_the_buildings_and_by_the_stock(stock, expected):
    """QA06 AC-1-4: four barracks (militia: 60 food, 20 gold): three militia's worth give 3, a hundred's worth 4."""
    assert power.capacity(stock, [(60, 0, 20, 0)] * 4) == expected


def test_capacity_pays_the_cheapest_units_first():
    """QA06 AC-1-4: with gold for one unit only, the cheaper one is made, and each unit takes its cost."""
    assert power.capacity((500, 500, 100, 0), [(60, 0, 75, 0), (0, 25, 45, 0), (80, 0, 0, 0)]) == 2


def test_military_production_counts_finished_standing_buildings_the_stock_can_serve():
    """QA06 AC-1-4: two barracks and a stable, resources for all; a building under construction does not count."""
    buildings = [_building('Barracks'), _building('Barracks'), _building('Stable'), _building('Archery Range', done=10 ** 9)]
    plog = {1: [_record(0, food=1000, wood=1000, gold=1000)]}

    assert _measure(buildings=buildings, plog=plog)['mil']['1'] == [3, 3, 3]


def test_military_production_drops_when_a_building_is_destroyed_or_the_stock_runs_out():
    """QA06 AC-1-4: the value falls at once in both cases."""
    buildings = [_building('Barracks'), _building('Barracks', gone=30_000), _building('Barracks', t0=0, done=30_000)]
    plog = {1: [_record(0, food=1000, gold=1000), _record(60_000, food=10, gold=1000)]}

    assert _measure(buildings=buildings, plog=plog)['mil']['1'] == [2, 2, 0]


def test_military_production_knows_each_kind_of_building():
    """QA06 AC-1-4: barracks, archery range, stable, siege workshop, castle, monastery, dock; houses make nothing."""
    names = ['Barracks', 'Archery Range', 'Stable', 'Siege Workshop', 'Castle', 'Monastery', 'Dock', 'House', 'Town Center']
    plog = {1: [_record(0, food=5000, wood=5000, gold=5000)]}

    assert _measure(buildings=[_building(n) for n in names], plog=plog)['mil']['1'][0] == 7


def test_civil_production_counts_town_centers_docks_and_markets_from_the_full_stock():
    """QA06 AC-1-5: villager, fishing ship, trade cart; the stock is not shared with military production."""
    buildings = [_building('Town Center'), _building('Dock'), _building('Market'), _building('Barracks')]
    plog = {1: [_record(0, food=60, wood=75)]}
    got = _measure(buildings=buildings, plog=plog)

    assert got['civ']['1'] == [2, 2, 2]  # a villager and a fishing ship; no gold for the trade cart
    assert got['mil']['1'] == [0, 0, 0]  # a militia needs gold; a galley needs more wood and gold


def test_production_belongs_to_the_owner_of_the_building():
    """QA06 AC-1-4, AC-1-5: each player's buildings and stock."""
    plog = {1: [_record(0, food=500, gold=500)], 2: [_record(0, food=500, gold=500)]}
    got = _measure(buildings=[_building('Barracks', p=2), _building('Town Center', p=2)], plog=plog)

    assert (got['mil']['1'][0], got['mil']['2'][0], got['civ']['2'][0]) == (0, 1, 1)


def test_a_defeated_player_has_no_stock_and_no_production_from_the_defeat_on():
    """QA06 AC-1-3, AC-1-4, AC-1-5: the log keeps the resources a defeated player had left; they are no power."""
    plog = {1: [_record(0, food=500, gold=500)]}
    got = power.measure([], [_building('Barracks'), _building('Town Center')], plog, {1, 2}, MIN, NAMES, {1: 30_000})

    assert (got['stock']['1'], got['mil']['1'], got['civ']['1']) == ([1000, 0, 0], [1, 0, 0], [1, 0, 0])
    at_the_end = power.measure([], [], plog, {1, 2}, MIN, NAMES, {1: MIN + 2_000})
    assert at_the_end['stock']['1'] == [1000, 1000, 0]  # the defeat that ends the game, noted after the last record


def test_offense_is_the_kills_and_razings_of_the_last_five_minutes():
    """QA06 AC-1-6: what was done more than 5 minutes ago no longer counts."""
    plog = {1: [_record(0), _record(MIN, kills=4, razings=1), _record(3 * MIN, kills=6, razings=1)]}
    got = _measure(plog=plog, duration=9 * MIN)['offense']['1']

    assert got[2] == 5 and got[6] == 7          # at 1:00 and 3:00
    assert got[11] == 7 and got[12] == 2        # at 5:30 all seven, at 6:00 the first five are older than 5 minutes
    assert got[16] == 0 and got[-1] == 0        # at 8:00 nothing in the last 5 minutes


def test_measure_returns_one_value_per_time_for_every_player_and_measure():
    """QA06 US-1: the shape of the data the page reads."""
    got = _measure(duration=70_000)

    assert got['step'] == 30_000
    assert set(got) == {'step', 'army', 'stock', 'gather', 'mil', 'civ', 'offense'}
    assert all(set(got[m]) == {'1', '2'} and all(len(v) == 4 for v in got[m].values()) for m in got if m != 'step')
