"""Verified purple neon parts; experimental fitment on bikes and military models.

Names/items reproduce the Tempesta donor, documented in TEMPESTA-COSMETICS.md.
Slots belong to the recipient model. Never change its spec, wheels or weapons.
"""
import struct

import featurelib as fl

PURPLE = {
    'front': (0x3526364f, 0x42b7407e),
    'back': (0x2ec0e71f, 0x85845214),
    'side': (0x924557af, 0xdb27eec9),
}


def eligible(mh):
    import garage as g
    return g.MODELS.get(mh, {}).get('class') in ('Bikes', 'Military') and mh not in g.HELD_BACK


def slot(mh, direction):
    import garage as g
    return g.J('slotid_vmod_%s_base_lightmod_neonlight_%s' % (g.MODELS[mh]['name'], direction))


def requests(raw, experimental):
    import garage as g
    if not isinstance(raw, list) or len(raw) > g.MAX_VEHICLES:
        raise fl.FeatureError('bad_request')
    out = []
    for x in raw:
        if not isinstance(x, dict) or set(x) != {'key', 'purple'} or type(x['purple']) is not bool:
            raise fl.FeatureError('bad_request')
        key = g._hexid(x['key'], 'bad_request')
        if not key or any(e['key'] == key for e in out):
            raise fl.FeatureError('bad_request')
        out.append({'key': key, 'purple': x['purple']})
    if out and not experimental:
        raise fl.FeatureError('experimental_only')
    return out


def states(v, recs):
    """Separate edit capability: preserve ordinary mod/plate/export restrictions.

    _plates checks indoor parking and unique references across all inventories.
    Its layout restriction also includes plate/spec constraints which lighting does
    not need. Here require a valid CRC and parsed part record, and either the native
    inventory item or a supported military delivery alias. No other mismatch passes.
    """
    import garage as g
    out = {}
    for r in v['vehicles']:
        out[r['guid']] = {'key': None, 'index': None, 'model': None, 'why': 'read_only', 'words': None, 'slots': {}}
    for guid, car in g._plates(v, recs).items():
        st, r = out[guid], v['by_guid'][guid]
        st.update(key=car['key'], index=car['index'], why=car['why'])
        if car['index'] is None or car['why'] not in (None, 'no_plate', 'street_record', 'layout'):
            continue
        raw = g._record_raw(recs[car['index']])
        mh = g._record_model(raw)
        words = g.record_words(raw) if raw is not None else None
        if not eligible(mh) or words is None:
            st['why'] = 'read_only'
            continue
        native = r['item'] == g.MODELS[mh]['item']
        alias = mh in g.CALLABLE and r['item'] in {g.MODELS[m]['item'] for m in g.SLOT_CARS}
        if not (native or alias):
            st['why'] = 'layout'
            continue
        st.update(model=mh, words=list(words), why=None)
        for direction, (part, item) in PURPLE.items():
            sh = slot(mh, direction)
            ws = [w for w in words if w == part]
            rows = [k for k in v['kids'].get(guid, ()) if k['slot'] == sh]
            # Unknown colors, duplicate/complex rows and stacked parts are left alone.
            locked = len(ws) > 1 or len(rows) > 1 or any(
                k['list'] != 1 or k['item'] != item or v['kids'].get(k['guid']) or
                k['qty'] != 1 or k['eq'] for k in rows)
            st['slots'][direction] = {'word': part if ws else None, 'words': ws, 'rows': rows,
                                      'slot': sh, 'locked': bool(locked)}
    return out


def describe(st):
    if not st:
        return {'editable': False, 'purple': False, 'why': 'read_only', 'partial': False}
    installed = [ss['word'] == PURPLE[d][0] and len(ss['rows']) == 1 and
                 ss['rows'][0]['item'] == PURPLE[d][1] and not ss['locked'] for d, ss in st['slots'].items()]
    locked = any(ss['locked'] for ss in st['slots'].values())
    why = st['why'] or ('mod_slot_locked' if locked else None)
    return {'editable': why is None, 'purple': len(installed) == 3 and all(installed),
            'partial': any(ss['words'] or ss['rows'] for ss in st['slots'].values()) and not all(installed), 'why': why}


def plan(req, v, state):
    import garage as g
    out = []
    for e in req['underglow']:
        hits = [r for r in v['vehicles'] if r['cols'][g.V_KEY] & g.M32 == e['key']]
        if len(hits) != 1:
            raise fl.FeatureError('record_shared' if hits else 'stale_item')
        r = hits[0]
        st = state[r['guid']]
        if st['why'] is not None:
            raise fl.FeatureError('read_only')
        want = {d: pair if e['purple'] else (None, 0) for d, pair in PURPLE.items()}
        words, remove, add, changes = g._mod_changes(st, want)
        if changes:
            out.append({'guid': r['guid'], 'row': r, 'state': st, 'words': words, 'remove': remove, 'add': add,
                        'changes': changes, 'want': want, 'swap': set(), 'underglow': True, 'purple': e['purple']})
    return out


def for_build(mh, build, children):
    import garage as g
    if not eligible(mh) or build is None:
        raise fl.FeatureError('mod_no_record')
    before = g._build_words(build)
    words = list(before)
    rows = []
    for direction, (part, item) in PURPLE.items():
        sh = slot(mh, direction)
        if words.count(part) > 1 or any(sl == sh for _it, sl, _eq in children):
            raise fl.FeatureError('mod_slot_locked')
        if part not in words:
            words.append(part)
        rows.append((item, sh, False))
    if build.get('kind') == 'stock':
        build = dict(build, parts_hex=struct.pack('<%dI' % len(words), *words).hex(),
                     words=len(words), bytes=build['bytes'] + 4 * (len(words) - len(before)))
        if build.get('parts') is not None:
            build['parts'] = tuple(words)
    else:
        raw, crc = g.record_set_words(bytes.fromhex(build['hex']), words)
        build = dict(build, hex=raw.hex(), crc=crc, words=len(words), bytes=len(raw))
    return build, rows
