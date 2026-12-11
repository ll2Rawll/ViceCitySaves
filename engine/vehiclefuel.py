"""Garage fuel fractions, traced through the game record reader and tank setter.

See docs/VEHICLE-FUEL.md. No handling, damage, inventory or cosmetic edits.
"""
from collections import Counter
from copy import deepcopy
import math
import struct
import zlib

import featurelib as fl

FULL = struct.pack('<f', 1.0)
EMPTY_STATE = FULL + bytes(8)


def inspect(raw):
    """Return (offset, fraction, reason). An absent minimal state is insertable."""
    import garage as g
    if raw is None or g.record_words(raw) is None:
        return None, None, 'layout'
    tlvs = g.record_tlvs(raw)
    if any(t == 1 for t, *_ in tlvs) or len({t for t, *_ in tlvs}) != len(tlvs):
        return None, None, 'layout'
    blocks = [x for x in tlvs if x[0] == 5]
    if not blocks:
        # Only the native garage form is extended. Unknown partial state stays intact.
        return None, None, None if [t for t, *_ in tlvs] == [7] and g.record_plate(raw) else 'layout'
    _, off, size, version = blocks[0]
    if (version, size) not in {(0, 4), (1, 12), (1, 60), (1, 64), (1, 68)}:
        return None, None, 'layout'
    value = struct.unpack_from('<f', raw, off)[0]
    if not math.isfinite(value) or not 0 <= value <= 1:
        return None, None, 'layout'
    return off, value, None


def refill(raw):
    import garage as g
    off, value, why = inspect(raw)
    if why:
        raise fl.FeatureError('read_only')
    if value == 1:
        return raw
    out = bytearray(raw)
    if off is None:
        # The game's v1 writer emits fuel + two empty collection counts.
        cut = g.record_tlvs(raw)[0][1] - 12
        out[cut:cut] = struct.pack('<III', 5, 12, 1) + EMPTY_STATE
        struct.pack_into('<I', out, 0, len(out))
    else:
        out[off:off + 4] = FULL
    result = bytes(out)
    if inspect(result)[1:] != (1.0, None) or g.record_words(result) != g.record_words(raw):
        raise fl.FeatureError('verify_failed')
    return result


def garage_extension(raw):
    """A plate plus fuel only, with no saved damage/scene state to disturb."""
    import garage as g
    off, value, why = inspect(raw)
    if why or off is None:
        return False
    tlvs = g.record_tlvs(raw)
    return [t for t, *_ in tlvs] == [5, 7] and (
        tlvs[0][2:] == (4, 0) or (tlvs[0][2:] == (12, 1) and raw[off + 4:off + 12] == bytes(8)))


def states(v, recs):
    """Unique owned records, including personal/storage and military delivery aliases."""
    import garage as g
    by_id, refs = {}, Counter()
    for i, rec in enumerate(recs):
        key = rec.get(g.K_REC_ID) if isinstance(rec, dict) else None
        if type(key) is int:
            by_id.setdefault(key & g.M32, []).append(i)
    for inv in v['invs']:
        obj = (inv.get(g.K_VEH) or {}) if isinstance(inv, dict) else {}
        refs.update(x & g.M32 for x in (obj.get(g.V_KEY) or {}).get('$data', []) if type(x) is int and x & g.M32)
    out = {}
    for row in v['vehicles']:
        key = row['cols'][g.V_KEY] & g.M32
        st = out[row['guid']] = dict(key=fl.hexid(key) if key else None, index=None,
                                     fraction=None, editable=False, why='no_record')
        if not key:
            continue
        if refs[key] != 1 or len(by_id.get(key, [])) != 1:
            st['why'] = 'shared'
            continue
        index = by_id[key][0]
        raw = g._record_raw(recs[index])
        model = g.MODELS.get(g._record_model(raw))
        if not model:
            st['why'] = 'layout'
            continue
        if model['name'] in ('bmx', 'cruiser', 'scorcher', 'tribike') or model['class'] == 'Trailers':
            st['why'] = 'no_tank'
            continue
        _, fraction, why = inspect(raw)
        st.update(index=index, fraction=fraction, editable=why is None, why=why)
    return out


def summary(state):
    return dict(ready=sum(s['editable'] and s['fraction'] != 1 for s in state.values()),
                full=sum(s['editable'] and s['fraction'] == 1 for s in state.values()),
                skipped=sum(not s['editable'] for s in state.values()))


def apply(b):
    """Fill compatible owned records; splice only their raw bytes and CRC fields."""
    import garage as g
    s = fl.Save(b)
    t = s.text(g.SEC_VEH)
    recs = fl.payload(t, g.SEC_VEH)[g.K_RECORDS]
    if not isinstance(recs, list):
        raise fl.FeatureError('garage_layout')
    state = states(g._view(s.text(g.SEC_INV)), recs)
    todo = [x for x in state.values() if x['editable'] and x['fraction'] != 1]
    if not todo:
        return b, []
    a, _ = fl.walk(t, fl.CODE, fl.key(g.SEC_VEH), g.K_RECORDS)
    elements = fl.elements(t, a)
    if len(elements) != len(recs):
        raise fl.FeatureError('verify_failed')
    expected, edits, log = deepcopy(recs), [], []
    for st in todo:
        i = st['index']
        rec = recs[i]
        raw = refill(g._record_raw(rec))
        crc = zlib.crc32(raw) & g.M32
        crc = g._s32(crc) if rec[g.K_REC_CRC] < 0 else crc
        members = {k: (a, z) for k, a, z in fl.members(t, elements[i][0])}
        span, toks = fl.typed_values(t, members[g.K_REC_BYTES][0])
        if span is None or [int(x) for x in toks] != rec[g.K_REC_BYTES]['$data']:
            raise fl.FeatureError('verify_failed')
        edits += [(span, b','.join(b'%d' % x for x in raw)), (members[g.K_REC_CRC], b'%d' % crc)]
        expected[i][g.K_REC_BYTES]['$data'] = list(raw)
        expected[i][g.K_REC_CRC] = crc
        log.append(dict(what='garage', step='fuel', key=st['key'], label='Fuel: ' + g.model_label(g._record_model(raw)),
                        **{'from': 'not stored' if st['fraction'] is None else '%g%%' % (st['fraction'] * 100),
                           'to': '100%', 'tested': False}))
    for (a, z), new in sorted(edits, reverse=True):
        t = t[:a] + new + t[z:]
    s.set_text(g.SEC_VEH, t)
    result = s.build()
    checked = fl.Save(result)
    if fl.payload(checked.text(g.SEC_VEH), g.SEC_VEH)[g.K_RECORDS] != expected or any(
            x != y for e, x, y in zip(s.ents, s.secs, checked.secs) if e[0] != g.SEC_VEH):
        raise fl.FeatureError('verify_failed')
    return result, log
