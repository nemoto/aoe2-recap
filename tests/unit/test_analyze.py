from aoe2_recap import logfile
from aoe2_recap.analyze import _build_state, _clusters, _flat, read_log

NEVER = 10 ** 9
FULL_200 = [(0, 200)]


def _attack(t, attacker, defender, x=50, y=50, unit=0):
    return (t, attacker, defender, x, y, 1, [unit])


def test_clusters_groups_attacks_by_place_and_time():
    """E01 AC-3-1: six attacks at one place are one battle; a seventh far later is not part of it."""
    hostile = [_attack(i * 1000, 1, 2, unit=i) for i in range(6)] + [_attack(400_000, 1, 2, unit=9)]

    got = _clusters(hostile)

    assert [(b['n'], b['ids']) for b in got] == [(6, {0, 1, 2, 3, 4, 5})]


def test_clusters_merges_both_directions_at_one_place():
    """E01 AC-3-1: the direction of attack does not split a battle; a is the side that struck first."""
    one_to_two = [_attack(i * 1000, 1, 2, unit=i) for i in range(4)]
    two_to_one = [_attack(i * 1000 + 500, 2, 1, x=52, y=51, unit=10 + i) for i in range(4)]

    got = _clusters(sorted(one_to_two + two_to_one))

    assert [(b['a'], b['by']) for b in got] == [(1, {1: 4, 2: 4})]


def test_clusters_separates_distant_places():
    """E01 AC-3-1: attacks at the same time but far apart are two battles."""
    here = [_attack(i * 1000, 1, 2, x=20, y=20, unit=i) for i in range(6)]
    there = [_attack(i * 1000 + 1, 1, 2, x=100, y=100, unit=10 + i) for i in range(6)]

    got = _clusters(sorted(here + there))

    assert [(b['x'], b['y']) for b in got] == [(20, 20), (100, 100)]


def test_clusters_drops_groups_below_the_minimum():
    """E01 AC-3-1: five attacks are not a battle."""
    assert _clusters([_attack(i * 1000, 1, 2, unit=i) for i in range(5)]) == []


def test_build_state_completes_when_hit_points_reach_full():
    """E01 AC-3-2: completion is the first time at full hit points."""
    hp = [(0, 1), (3000, 100), (6000, 200)]

    assert _build_state(hp, None, FULL_200) == (6000, [])


def test_build_state_foundation_that_disappears_is_never_completed():
    """E01 AC-3-2: a foundation gone at 1 hit point."""
    assert _build_state([(0, 1)], 5000, FULL_200) == (NEVER, [])


def test_build_state_reports_a_repaired_damage_span():
    """E01 AC-3-2: a drop below full and the return to full is one damaged span."""
    hp = [(0, 1), (3000, 200), (60000, 150), (90000, 200)]

    assert _build_state(hp, None, FULL_200) == (3000, [60000, 90000])


def test_build_state_damage_lasts_until_the_building_is_gone():
    """E01 AC-3-2: damage that is never repaired ends when the building is removed."""
    hp = [(0, 1), (3000, 200), (60000, 50)]

    assert _build_state(hp, 70000, FULL_200) == (3000, [60000, 70000])


def test_flat_adds_hold_point_before_a_late_move():
    """E01 AC-3-3: a point at the old position one step before the move."""
    pts = [(0, 1, 1), (3000, 2, 1), (60000, 9, 1)]

    assert _flat(pts, 3000) == [0, 1, 1, 3000, 2, 1, 57000, 2, 1, 60000, 9, 1]


def _player_record(player, food):
    return [player * 16 + 2, food] + [0] * 27


def _write_log(tmp_path):
    villager = 7
    new = [villager * 16 + 3, 1, 83, 904, 40, 80, 0, 25, 0]
    ints = ([0, 4, 2, 120, 120] + [1, 0, 1] + new + _player_record(1, 200)
            + [1, 3000, 1] + [villager * 16 + 4, 44 + 84 * 1024] + [villager * 16 + 6, 20]
            + [villager * 16 + 7, 9] + [villager * 16 + 5])
    path = tmp_path / 'game.xsdat'
    logfile.write_ints(path, ints)
    return path


def test_read_log_returns_the_history_of_each_object(tmp_path):
    """E01 AC-3-4: owner, type, class without the 900 offset, positions, hit points, targets, removal."""
    _head, things, _players, _attacks, _end = read_log(_write_log(tmp_path))

    unit = things[7]
    got = {k: unit[k] for k in ('p', 'obj', 'cls', 't0', 'gone', 'pts', 'hp', 'tgt')}
    assert got == dict(p=1, obj=83, cls=4, t0=0, gone=3000, pts=[(0, 10.0, 20.0), (3000, 11.0, 21.0)],
                       hp=[(0, 25), (3000, 20)], tgt=[(0, 0), (3000, 9)])


def test_read_log_returns_header_player_values_attacks_and_end_time(tmp_path):
    """E01 AC-3-4: the header, player values with their time, target changes as attacks, the last time."""
    head, _things, players, attacks, end = read_log(_write_log(tmp_path))

    assert head == dict(version=4, players=2, width=120, height=120)
    assert [(t, v['food']) for t, v in players[1]] == [(0, 200)]
    assert attacks == [(3000, 7, 9)]
    assert end == 3000
