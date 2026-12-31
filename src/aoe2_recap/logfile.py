"""Read the .xsdat written by a2log.xs (a sequence of 32-bit integers)."""

import struct

HEADER, TICK, PLAYER, NEW, POS, GONE, HP, TARGET, OBJECT, OWNER, MAXHP = range(11)
NAMES = ['HEADER', 'TICK', 'PLAYER', 'NEW', 'POS', 'GONE', 'HP', 'TARGET', 'OBJECT', 'OWNER', 'MAXHP', '(11)']
# Kind 11 is no longer written. Some old logs contain it (one word, no arguments), so its length
# is kept here to keep reading from stopping at it
ARGS = {HEADER: 4, TICK: 2, PLAYER: 28, NEW: 8, POS: 1, GONE: 0, HP: 1, TARGET: 1, OBJECT: 1, OWNER: 1, MAXHP: 1, 11: 0}
PLAYER_FIELDS = (['food', 'wood', 'stone', 'gold', 'pop', 'military', 'age', 'kills', 'razings', 'killed', 'razed']
                 + [f'kills_p{i}' for i in range(1, 9)] + [f'razings_p{i}' for i in range(1, 9)] + ['alive'])


def read_ints(path):
    data = open(path, 'rb').read()
    n = len(data) // 4
    return list(struct.unpack(f'<{n}i', data[:n * 4]))


def records(ints):
    """Yield (kind, number, arguments). Stops where the data is cut off."""
    i = 0
    while i < len(ints):
        kind, num = ints[i] & 15, ints[i] >> 4
        n = ARGS.get(kind)
        if n is None or i + 1 + n > len(ints):
            return
        yield kind, num, ints[i + 1:i + 1 + n]
        i += 1 + n


def unpack_pos(v):
    """Turn a POS value back into (x, y, z) in tiles."""
    return (v & 1023) / 4, ((v >> 10) & 1023) / 4, (v >> 20) / 4


def split_games(ints):
    """Split the logs appended to one file into one integer sequence per game. HEADER marks the start of a game."""
    games, start, i = [], None, 0
    while i < len(ints):
        kind = ints[i] & 15
        n = ARGS.get(kind)
        if n is None or i + 1 + n > len(ints):
            break
        if kind == HEADER and ints[i] >> 4 == 0:
            if start is not None:
                games.append(ints[start:i])
            start = i
        i += 1 + n
    if start is not None:
        games.append(ints[start:i])
    return games


def first_header(ints):
    """The index of the first HEADER reached by reading records from the start. None when there is none."""
    i = 0
    while i < len(ints):
        kind = ints[i] & 15
        n = ARGS.get(kind)
        if n is None or i + 1 + n > len(ints):
            return None
        if kind == HEADER and ints[i] >> 4 == 0:
            return i
        i += 1 + n
    return None


def write_ints(path, ints):
    with open(path, 'wb') as f:
        f.write(struct.pack(f'<{len(ints)}i', *ints))


def duration_ms(ints):
    """The last time in a log."""
    last = 0
    for kind, _num, args in records(ints):
        if kind == TICK:
            last = args[0]
    return last
