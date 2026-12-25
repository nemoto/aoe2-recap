from aoe2_recap import logfile

HEADER = [0, 4, 3, 144, 144]
TICK = [1, 5000, 2]
POS_77 = [77 * 16 + 4, 10 + 20 * 1024 + 3 * 1048576]
GONE_77 = [77 * 16 + 5]


def test_records_yields_kind_number_and_arguments_in_order():
    """E01 AC-2-2: records come out in order with their arguments."""
    got = list(logfile.records(HEADER + TICK + POS_77 + GONE_77))

    assert got == [(0, 0, [4, 3, 144, 144]), (1, 0, [5000, 2]), (4, 77, POS_77[1:]), (5, 77, [])]


def test_records_stops_at_the_last_complete_record():
    """E01 AC-2-2: a record cut off in the middle ends the reading."""
    cut_hp_record = [9 * 16 + 6]

    got = list(logfile.records(HEADER + TICK + cut_hp_record))

    assert got == [(0, 0, [4, 3, 144, 144]), (1, 0, [5000, 2])]


def test_records_skips_a_kind_that_is_no_longer_written():
    """E01 AC-2-2: kind 11 has no arguments and does not stop the reading."""
    old_kind = [18 * 16 + 11]

    got = list(logfile.records(HEADER + old_kind + TICK))

    assert got == [(0, 0, [4, 3, 144, 144]), (11, 18, []), (1, 0, [5000, 2])]


def test_unpack_pos_returns_tiles():
    assert logfile.unpack_pos(POS_77[1]) == (2.5, 5.0, 0.75)


def test_split_games_cuts_at_each_header_and_drops_truncated_tail():
    """E01 AC-2-1: one integer sequence per game; the cut-off tail is dropped."""
    one = [0, 4, 3, 144, 144, 1, 3000, 0, 7 * 16 + 5]
    two = [0, 4, 3, 120, 120, 1, 9000, 0]
    cut_tick = [1, 5]

    assert logfile.split_games(one + two + cut_tick) == [one, two]


def test_split_games_ignores_data_before_the_first_header():
    """E01 AC-2-1: integers before the first header belong to no game."""
    game = HEADER + TICK

    assert logfile.split_games(TICK + game) == [game]


def test_duration_ms_is_the_time_of_the_last_tick():
    assert logfile.duration_ms(HEADER + [1, 3000, 0] + [1, 9000, 0]) == 9000


def test_write_ints_and_read_ints_round_trip(tmp_path):
    ints = HEADER + TICK + [-1]
    path = tmp_path / 'a.xsdat'

    logfile.write_ints(path, ints)

    assert logfile.read_ints(path) == ints
