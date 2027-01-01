from aoe2_recap import logfile
from aoe2_recap.analyze import _build_state, _clusters, _defeats, _flat, _result, read_log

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


class _Resign:
    name = 'RESIGN'


class _Move:
    name = 'MOVE'


def _alive(*flags):
    return [(i * 12000, {'alive': flag}) for i, flag in enumerate(flags)]


def test_defeats_takes_a_resignation_from_the_replay_actions():
    """QF03: a RESIGN action is a defeat at its time; other actions and unknown players are not."""
    body = [(1000, 'action', (_Move(), {'player_id': 2})), (5000, 'action', (_Resign(), {'player_id': 2})),
            (6000, 'action', (_Resign(), {'player_id': 7}))]

    assert _defeats(body, {}, {1, 2}) == {2: 5000}


def test_defeats_takes_a_chat_line_after_the_last_record_that_shows_the_player_alive():
    """QF03: the last conquered player is announced with a chat line that starts with the player mark; the log ends before it."""
    body = [(90000, 'chat', '<player_id,3,-1> が敗北しました。')]

    assert _defeats(body, {3: _alive(1, 1, 1)}, {1, 2, 3}) == {3: 90000}


def test_defeats_takes_two_chat_lines_between_the_last_record_and_the_end():
    """QF03: two foes that fall after the last player record, seconds apart, are both defeated."""
    body = [(40000, 'chat', '<player_id,2,-1> が敗北しました。'), (49000, 'chat', '<player_id,3,-1> が敗北しました。')]

    assert _defeats(body, {2: _alive(1, 1, 1, 1), 3: _alive(1, 1, 1, 1)}, {1, 2, 3}) == {2: 40000, 3: 49000}


def test_defeats_ignores_a_chat_line_when_the_log_shows_the_player_alive_later():
    """QF03: a line of that shape followed by a record with the alive flag 1 is some other announcement."""
    body = [(20000, 'chat', '<player_id,2,-1> started building a Wonder!')]

    assert _defeats(body, {2: _alive(1, 1, 1)}, {1, 2}) == {}


def test_defeats_does_not_move_a_defeat_to_an_earlier_line_of_the_same_player():
    """QF03: an early announcement does not become the time of a defeat that the log shows much later."""
    body = [(5000, 'chat', '<player_id,2,-1> started building a Wonder!'), (30000, 'chat', '<player_id,2,-1> が敗北しました。')]

    assert _defeats(body, {2: _alive(1, 1, 1, 0)}, {1, 2}) == {2: 30000}


def test_defeats_ignores_a_chat_line_when_the_log_never_showed_the_player_alive():
    """QF03: without an alive flag in the log (never 1) a chat line has nothing to agree with."""
    body = [(90000, 'chat', '<player_id,2,-1> が敗北しました。')]

    assert _defeats(body, {2: _alive(0, 0)}, {1, 2}) == {}


def test_defeats_ignores_chat_lines_with_something_before_the_player_mark():
    """QF03: age-up notices, attack warnings, the player's own chat and unknown players are not defeats."""
    body = [(40000, 'chat', '@#2<player_id,2,-1> が領主の時代に進化しました。'),
            (41000, 'chat', '<YELLOW>--警告: 4 <player_id,2,-1>から攻撃を受けています!!!--'),
            (42000, 'chat', '@#11 nemo: <player_id,2,-1>'), (43000, 'chat', '<player_id,9,-1> が敗北しました。')]

    assert _defeats(body, {2: _alive(1, 1), 9: _alive(1, 1)}, {1, 2}) == {}


def test_defeats_takes_the_alive_flag_of_the_log_when_it_drops():
    """QF03: a player whose alive flag goes from 1 to 0 is defeated at the first record with 0."""
    plog = {1: _alive(1, 1, 1), 2: _alive(1, 0, 0)}

    assert _defeats([], plog, {1, 2}) == {2: 12000}


def test_defeats_ignores_an_alive_flag_that_was_never_set():
    """QF03: a flag that is 0 from the first record says nothing (a log that does not carry it)."""
    assert _defeats([], {2: _alive(0, 0)}, {1, 2}) == {}


def test_defeats_ignores_an_alive_flag_that_comes_back():
    """QF03: a single 0 followed by 1 is an odd reading, not a defeat."""
    assert _defeats([], {2: _alive(1, 0, 1, 1)}, {1, 2}) == {}


def test_defeats_keeps_the_earliest_time_of_one_player():
    """QF03: the chat line comes before the log record that agrees with it; the earliest of the sources is the time."""
    body = [(20000, 'chat', '<player_id,2,-1> が敗北しました。'), (30000, 'action', (_Resign(), {'player_id': 2}))]

    assert _defeats(body, {2: _alive(1, 1, 0)}, {1, 2}) == {2: 20000}


def _player(n, team, ai=True):
    return dict(n=n, team=team, ai=ai)


def test_result_is_a_win_when_every_foe_is_defeated():
    """QF03: a game that ends with the last foe conquered is a win."""
    players = [_player(1, 1, ai=False), _player(2, 2), _player(3, 3)]

    assert _result(players, {2: 1000, 3: 2000}) == 'win'


def test_result_is_a_loss_when_the_human_is_defeated():
    """QF03: the human's defeat decides the game even when a foe fell earlier."""
    players = [_player(1, 1, ai=False), _player(2, 2), _player(3, 3)]

    assert _result(players, {2: 1000, 1: 2000}) == 'loss'


def test_result_is_none_while_a_foe_is_left():
    """QF03: with one foe still in the game there is no result; an ally's defeat does not count."""
    players = [_player(1, 1, ai=False), _player(2, 1), _player(3, 3), _player(4, 4)]

    assert _result(players, {2: 500, 3: 1000}) == 'none'
