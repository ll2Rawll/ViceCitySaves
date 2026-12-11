"""App purple underglow: real writer/reader checks, not in-game rendering tests."""
import sys
from pathlib import Path

import pytest

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'engine'), str(Path(__file__).resolve().parent)]
import featurelib as fl
import garage as g
import garagearmed
import vehicleunderglow as glow
from test_vicecity_vehicles import empty_garage, free_spot, raw_record, MILITARY, BANSHEE

BIKES = tuple(fl.hexid(mh) for mh, m in g.MODELS.items() if m['class'] == 'Bikes')


def view(b):
    return g._view(fl.Save(b).text(g.SEC_INV))


def assert_glow(b, car, expected=True):
    raw = raw_record(b, car['key'])
    words = g.record_words(raw)
    assert g.record_set_words(raw, list(words))[0] == raw
    assert car['underglow'] == {'editable': True, 'purple': expected, 'partial': False, 'why': None}
    v = view(b)
    kids = v['kids'].get(int(car['guid'], 16), [])
    mh = int(car['model'], 16)
    for direction, (part, item) in glow.PURPLE.items():
        assert words.count(part) == int(expected)
        rows = [k for k in kids if k['slot'] == glow.slot(mh, direction)]
        assert [(k['item'], k['qty'], k['eq'], k['list']) for k in rows] == ([(item, 1, False, 1)] if expected else [])


@pytest.mark.parametrize('model', BIKES + MILITARY)
def test_add_every_bike_and_military_then_remove_only_glow(model):
    original = empty_garage()
    pick = {'model': model, 'spot': free_spot(original)}
    baseline, _ = g.apply(original, {'experimental': True, 'add': [pick]})
    choice = {'experimental': True, 'add': [{**pick, 'purpleUnderglow': True}]}
    out, log = g.apply(original, choice)
    assert next(x for x in log if x.get('step') == 'vehicle')['experimental']
    car, = g.read(out)['vehicles']
    assert_glow(out, car)
    assert g.apply(out, choice) == (out, [])
    before_car, = g.read(baseline)['vehicles']
    before_words = g.record_words(raw_record(baseline, before_car['key']))
    assert list(g.record_words(raw_record(out, car['key']))) == list(before_words) + [p for p, _ in glow.PURPLE.values()]
    remove = {'experimental': True, 'underglow': [{'key': car['key'], 'purple': False}]}
    removed, _ = g.apply(out, remove)
    assert_glow(removed, g.read(removed)['vehicles'][0], False)
    assert raw_record(removed, car['key']) == raw_record(baseline, before_car['key'])
    assert g.apply(removed, remove) == (removed, [])


@pytest.mark.parametrize('model', MILITARY)
@pytest.mark.parametrize('at_add', [False, True])
def test_military_alias_and_armed_parts_survive(model, at_add):
    b = empty_garage()
    pick = {'model': model, 'spot': free_spot(b), 'slotModel': BANSHEE}
    if int(model, 16) in garagearmed.ARMED:
        pick['armed'] = True
    base, _ = g.apply(b, {'experimental': True, 'add': [pick]})
    car, = g.read(base)['vehicles']
    choice = {'experimental': True, 'underglow': [{'key': car['key'], 'purple': True}]}
    if at_add:
        out, _ = g.apply(b, {'experimental': True, 'add': [{**pick, 'purpleUnderglow': True}]})
    else:
        out, _ = g.apply(base, choice)
    after, = g.read(out)['vehicles']
    assert_glow(out, after)
    assert after['model'] == model and after['slotModel'] == 'Banshee'
    assert after['item'] == car['item']
    words = g.record_words(raw_record(out, after['key']))
    assert set(g.record_words(raw_record(base, car['key']))) <= set(words)
    if pick.get('armed'):
        assert set(garagearmed.ARMED[int(model, 16)]['weapons']) <= set(words)
    assert g.apply(out, choice) == (out, [])
    # Portable export must retain its unrelated alias integrity restriction.
    import vehicleshare
    with pytest.raises(fl.FeatureError, match='read_only'):
        vehicleshare.export(out, after['key'])


def test_parked_bmx_roundtrip_preserves_every_other_value():
    b = empty_garage()
    b, _ = g.apply(b, {'add': [{'model': '43779c54', 'spot': free_spot(b)}]})
    car, = g.read(b)['vehicles']
    req = {'experimental': True, 'underglow': [{'key': car['key'], 'purple': True}]}
    out, log = g.apply(b, req)
    assert log[0]['step'] == 'underglow' and not log[0]['tested']
    assert_glow(out, g.read(out)['vehicles'][0])
    s0, s1 = fl.Save(b), fl.Save(out)
    assert {e[0] for e, a, c in zip(s0.ents, s0.secs, s1.secs) if a != c} == {g.SEC_INV, g.SEC_VEH}
    req['underglow'][0]['purple'] = False
    undone, _ = g.apply(out, req)
    # The JSON splicer can normalize whitespace; all decoded values are restored.
    assert raw_record(undone, car['key']) == raw_record(b, car['key'])
    for sec in (g.SEC_INV, g.SEC_VEH):
        assert fl.payload(fl.Save(undone).text(sec), sec) == fl.payload(fl.Save(b).text(sec), sec)


def test_verified_hash_names_and_target_slots():
    for direction, (part, item) in glow.PURPLE.items():
        name = 'cmn_lightmod_neonlights_%s_purple' % direction
        assert g.J(name) == part and g.J('vehiclemod_' + name) == item
    assert [glow.slot(g.J('tempesta'), d) for d in glow.PURPLE] == [0x48c6e648, 0xa10143a9, 0xbea5b5ba]
    assert set(BIKES) and len(MILITARY) == 8
    assert all(m['underglow'] for m in g.read(empty_garage())['catalogue'] if m['class'] in ('Bikes', 'Military'))


@pytest.mark.parametrize('raw', [None, {}, ['bad'], [{'key': '12345678', 'purple': 1}],
                                 [{'key': '12345678', 'purple': True, 'extra': True}],
                                 [{'key': '12345678', 'purple': True}] * 2])
def test_bad_requests_refused(raw):
    with pytest.raises(fl.FeatureError, match='bad_request'):
        g.apply(empty_garage(), {'experimental': True, 'underglow': raw})


def test_opt_in_eligibility_and_record_are_required():
    b = empty_garage()
    pick = {'model': '43779c54', 'spot': free_spot(b), 'purpleUnderglow': True}
    with pytest.raises(fl.FeatureError, match='experimental_only'):
        g.apply(b, {'add': [pick]})
    for changes in ({'purpleUnderglow': 1}, {'record': 'none'}, {'model': BANSHEE}):
        with pytest.raises(fl.FeatureError, match='bad_request'):
            g.apply(b, {'experimental': True, 'add': [{**pick, **changes}]})
    b, _ = g.apply(b, {'add': [{'model': BANSHEE, 'spot': free_spot(b)}]})
    key = g.read(b)['vehicles'][0]['key']
    req = {'underglow': [{'key': key, 'purple': True}]}
    with pytest.raises(fl.FeatureError, match='experimental_only'):
        g.apply(b, req)
    with pytest.raises(fl.FeatureError, match='read_only'):
        g.apply(b, {**req, 'experimental': True})


def test_conflicting_lighting_rows_are_locked():
    b = empty_garage()
    b, _ = g.apply(b, {'experimental': True, 'add': [{'model': '43779c54', 'spot': free_spot(b), 'purpleUnderglow': True}]})
    s = fl.Save(b)
    v = view(b)
    recs = fl.payload(s.text(g.SEC_VEH), g.SEC_VEH)[g.K_RECORDS]
    car = v['vehicles'][0]
    row = next(k for k in v['kids'][car['guid']] if k['slot'] == glow.slot(g.J('bmx'), 'front'))
    row['item'] = 0x12345678  # unrecognized color; plan must never remove/overwrite it
    st = glow.states(v, recs)
    assert glow.describe(st[car['guid']])['why'] == 'mod_slot_locked'
    with pytest.raises(fl.FeatureError, match='mod_slot_locked'):
        glow.plan({'underglow': [{'key': car['cols'][g.V_KEY] & g.M32, 'purple': True}]}, v, st)


@pytest.mark.parametrize('damage', ['crc', 'duplicate_record', 'unparked', 'wrong_item'])
def test_invalid_or_ambiguous_vehicle_never_becomes_editable(damage):
    b = empty_garage()
    b, _ = g.apply(b, {'add': [{'model': '43779c54', 'spot': free_spot(b)}]})
    v = view(b)
    recs = fl.payload(fl.Save(b).text(g.SEC_VEH), g.SEC_VEH)[g.K_RECORDS]
    r = v['vehicles'][0]
    key = r['cols'][g.V_KEY] & g.M32
    rec = next(x for x in recs if x[g.K_REC_ID] & g.M32 == key)
    if damage == 'crc':
        rec[g.K_REC_CRC] ^= 1
    elif damage == 'duplicate_record':
        recs.append(dict(rec))
    elif damage == 'unparked':
        r['parent_guid'] = 0
    else:
        r['item'] = 0x12345678
    state = glow.states(v, recs)
    assert not glow.describe(state[r['guid']])['editable']
    with pytest.raises(fl.FeatureError, match='read_only'):
        glow.plan({'underglow': [{'key': key, 'purple': True}]}, v, state)


def test_custom_bmx_wheel_builds_keep_all_their_parts():
    import streetbuilds
    import vehicleshare as vs
    builds = [b for b in streetbuilds.catalogue()['builds'] if b.get('family') == 'BMX']
    assert len(builds) == 6
    for build in builds:
        b = empty_garage()
        b, _ = g.apply(b, {'experimental': True, 'shared': [{'code': build['code'], 'spot': free_spot(b)}]})
        car, = g.read(b)['vehicles']
        before = vs.export(b, car['key'])['car']
        out, _ = g.apply(b, {'experimental': True, 'underglow': [{'key': car['key'], 'purple': True}]})
        assert_glow(out, g.read(out)['vehicles'][0])
        after = vs.export(out, car['key'])['car']
        assert after['words'] == before['words'] + [fl.hexid(p) for p, _ in glow.PURPLE.values()]
        assert after['rows'][:len(before['rows'])] == before['rows']
        assert {k: v for k, v in after.items() if k not in ('words', 'rows')} == {k: v for k, v in before.items() if k not in ('words', 'rows')}
