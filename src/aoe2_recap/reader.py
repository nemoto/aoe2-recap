"""Read a replay file (.aoe2record).

The header is read with mgz.fast.header, patched for save version 68.9. The body is read with
mgz.fast.operation. WORK and AI_ORDER (orders to AI units), whose coordinates mgz does not
extract, are read from the raw bytes here.
"""

import inspect
import io
import struct
import warnings
from pathlib import Path


warnings.filterwarnings('ignore', category=SyntaxWarning)

from mgz import fast  # noqa: E402
from mgz.fast import header as fh  # noqa: E402


# Since save version 67 each player block ends with one more string.
# mgz 1.8.51 does not skip it and fails at the second player.
_OLD = (
    '        if save >= 64.3:\n'
    '            data.read(4)\n'
    '\n'
    '        players.append'
)
_NEW = (
    '        if save >= 64.3:\n'
    '            data.read(4)\n'
    '        if save >= 67:\n'
    '            de_string(data)\n'
    '\n'
    '        players.append'
)
# Where mgz skips 8 bytes there is in fact "a count + a list of (4 bytes, string, 4 bytes)".
# A game on a map that loads an XS script (#includeXS) has one entry here: the name of the script.
_OLD2 = (
    '    if save >= 25.02:\n'
    '        data.read(8)\n'
    '    guid = data.read(16)'
)
_NEW2 = (
    '    if save >= 25.02:\n'
    "        for _ in range(unpack('<Q', data)):\n"
    '            data.read(4)\n'
    '            de_string(data)\n'
    '            data.read(4)\n'
    '    guid = data.read(16)'
)
_ORIGINAL_PARSE_DE = fh.parse_de


def _patched_parse_de():
    src = inspect.getsource(_ORIGINAL_PARSE_DE)
    if _OLD not in src:
        raise RuntimeError('parse_de of mgz is not what this tool expects (mgz==1.8.51 is assumed)')
    if _OLD2 not in src:
        raise RuntimeError('parse_de of mgz is not what this tool expects (mgz==1.8.51 is assumed)')
    scope = dict(fh.__dict__)
    exec(src.replace(_OLD, _NEW).replace(_OLD2, _NEW2), scope)
    return scope['parse_de']


def read_header(path):
    """Read the header. When the patched parser fails, the unpatched mgz parser is tried too."""
    last = None
    for parse_de in (_patched_parse_de(), _ORIGINAL_PARSE_DE):
        fh.parse_de = parse_de
        try:
            with open(path, 'rb') as f:
                return fh.parse(f)
        except RuntimeError as e:
            last = e
        finally:
            fh.parse_de = _ORIGINAL_PARSE_DE
    raise RuntimeError(f'cannot read the header: {last}')


def _raw_work(b):
    """WORK: target, x, y, 4 unknown bytes, count, unit IDs."""
    target, x, y, _, n = struct.unpack_from('<i2fII', b, 3)
    ids = struct.unpack_from(f'<{n}I', b, 23) if 0 < n < 200 else ()
    return dict(object_ids=list(ids), target_id=target, x=x, y=y)


def _raw_ai_order(b):
    """AI_ORDER: count, first unit ID, target, 0, order type, x, y, 12 unknown bytes.

    When the count is 2 or more, the IDs of all units follow.
    Order type 700 is an attack on the target, 710 a group move (others: 705, 706, ...).
    """
    n, first, target, _, order_type, x, y = struct.unpack_from('<IIiII2f', b, 3)
    if not 0 < n < 500:
        return {}
    ids = [first] if n == 1 else list(struct.unpack_from(f'<{n}I', b, 43))
    return dict(object_ids=ids, target_id=target, x=x, y=y, order_type=order_type)


_RAW = {fast.Action.WORK: _raw_work, fast.Action.AI_ORDER: _raw_ai_order}


def read_body(path):
    """Read the body from the start and yield (elapsed ms, kind, payload).

    Kinds are 'action' (payload is (Action, dict)) and 'chat' (payload is str).
    The last item is (elapsed ms, 'end', error text or None).
    """
    data = Path(path).read_bytes()
    (header_len,) = struct.unpack_from('<I', data)
    f = io.BytesIO(data)
    f.seek(header_len)
    fast.meta(f)
    t = 0
    error = None
    while True:
        pos = f.tell()
        try:
            op, payload = fast.operation(f)
        except EOFError:
            break
        except RuntimeError as e:
            error = str(e)
            break
        if op == fast.Operation.SYNC:
            t += payload[0]
        elif op == fast.Operation.ACTION:
            action, d = payload
            if action in _RAW:
                (length,) = struct.unpack_from('<I', data, pos + 4)
                raw = data[pos + 9 : pos + 8 + length]
                try:
                    d = {**d, **_RAW[action](raw)}
                except struct.error:
                    pass
            yield t, 'action', (action, d)
        elif op == fast.Operation.CHAT:
            yield t, 'chat', payload.decode('utf-8', 'replace')
    yield t, 'end', error
