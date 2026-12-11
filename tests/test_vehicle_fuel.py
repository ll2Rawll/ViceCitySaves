"""Fuel record preservation and bulk integration; no private saves or gameplay claims."""
import struct
import sys
import zlib
from pathlib import Path

import pytest

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'engine'), str(Path(__file__).resolve().parent)]
import featurelib as fl
import garage as g
import vehiclefuel as fuel
import synth
from test_vicecity_vehicles import empty_garage, free_spot, raw_record, BANSHEE, MILITARY


def car_save(model=BANSHEE, **extra):
    b = empty_garage()
    return g.apply(b, {'experimental': True, 'add': [{'model': model, 'spot': free_spot(b), **extra}]})[0]


def edit_records(b, edit):
    s = fl.Save(b)
    payload = fl.payload(s.text(g.SEC_VEH), g.SEC_VEH)
    edit(payload[g.K_RECORDS])
    s.set_text(g.SEC_VEH, synth.code_section(g.SEC_VEH, payload))
    return s.build()


def with_raw(b, raw, *, signed=False):
    def edit(recs):
        recs[0][g.K_REC_BYTES]['$data'] = list(raw)
        crc = zlib.crc32(raw) & g.M32
        recs[0][g.K_REC_CRC] = g._s32(crc) if signed else crc
    return edit_records(b, edit)


def block(raw, value=.25, size=12, version=1, extra=b''):
    # Synthetic unrelated payload bytes help detect broad block resets.
    data = struct.pack('<f', value) + bytes((n * 13 + 9) % 256 for n in range(size - 4))
    cut = g.record_tlvs(raw)[0][1] - 12
    result = bytearray(raw[:cut] + struct.pack('<III', 5, size, version) + data + extra + raw[cut:])
    struct.pack_into('<I', result, 0, len(result))
    return bytes(result)


@pytest.mark.parametrize('size,version', [(4, 0), (12, 1), (60, 1), (64, 1), (68, 1)])
@pytest.mark.parametrize('value', [0, .25, .671203076839447, 1])
def test_only_four_fuel_bytes_change(size, version, value):
    b = car_save()
    key = g.read(b)['vehicles'][0]['key']
    raw = block(raw_record(b, key), value, size, version)
    b = with_raw(b, raw, signed=True)
    out, log = g.apply(b, {'refuelAll': True})
    after = raw_record(out, key)
    off = fuel.inspect(raw)[0]
    assert after == raw[:off] + fuel.FULL + raw[off + 4:]
    assert bool(log) == (value != 1)
    assert g.apply(out, {'refuelAll': True}) == (out, [])
    before_s, after_s = fl.Save(b), fl.Save(out)
    assert all(a == c for e, a, c in zip(before_s.ents, before_s.secs, after_s.secs) if e[0] != g.SEC_VEH)
    assert g.read(out)['fuel'] == {'ready': 0, 'full': 1, 'skipped': 0}


def test_native_record_gains_only_minimal_state_and_keeps_edit_capabilities():
    b = car_save()
    before, = g.read(b)['vehicles']
    raw = raw_record(b, before['key'])
    out, log = g.apply(b, {'refuelAll': True})
    after, = g.read(out)['vehicles']
    filled = raw_record(out, before['key'])
    off, value, why = fuel.inspect(filled)
    assert (value, why) == (1, None)
    assert filled[off:off + 12] == fuel.EMPTY_STATE
    removed = bytearray(filled[:off - 12] + filled[off + 12:])
    struct.pack_into('<I', removed, 0, len(removed))
    assert bytes(removed) == raw
    for key in ('plateEdit', 'upgradeEdit', 'modEdit', 'ownerEdit', 'model', 'item', 'plate', 'spotId'):
        assert after[key] == before[key]
    assert log[0]['step'] == 'fuel'
    assert g.apply(out, {'refuelAll': True}) == (out, [])
    # Follow-up edits must retain the full fuel block.
    plate = {'key': before['key'], 'from': before['plate'], 'to': 'GAS MAX'}
    edited, _ = g.apply(out, {'plates': [plate]})
    assert fuel.inspect(raw_record(edited, before['key']))[1] == 1
    edited, _ = g.apply(edited, {'upgrades': [{'key': before['key'], 'add': ['turbo']}]})
    assert fuel.inspect(raw_record(edited, before['key']))[1] == 1
    assert 'turbo' in g.read(edited)['vehicles'][0]['upgrades']['installed']
    import vehicleshare
    assert vehicleshare.export(edited, before['key'])['car']['model'] == BANSHEE


@pytest.mark.parametrize('model', MILITARY + ('2ef89e46',))
def test_add_and_fill_together_preserves_armed_alias_and_underglow(model):
    import garagearmed
    extra = {'purpleUnderglow': True}
    if model in MILITARY:
        extra['slotModel'] = BANSHEE
        if int(model, 16) in garagearmed.ARMED:
            extra['armed'] = True
    b = empty_garage()
    pick = {'model': model, 'spot': free_spot(b), **extra}
    base, _ = g.apply(b, {'experimental': True, 'add': [pick]})
    out, _ = g.apply(b, {'experimental': True, 'add': [pick], 'refuelAll': True})
    before, after = g.read(base)['vehicles'][0], g.read(out)['vehicles'][0]
    for k in ('model', 'item', 'slotModel', 'underglow', 'installedParts'):
        assert after[k] == before[k]
    assert g.record_words(raw_record(base, before['key'])) == g.record_words(raw_record(out, after['key']))
    assert after['fuel']['fraction'] == 1
    assert fl.Save(base).text(g.SEC_INV) == fl.Save(out).text(g.SEC_INV)


@pytest.mark.parametrize('value', [None, 1, 'all', [], {}])
def test_invalid_request(value):
    with pytest.raises(fl.FeatureError, match='bad_request'):
        g.apply(empty_garage(), {'refuelAll': value})


@pytest.mark.parametrize('value,size,version', [(float('nan'), 12, 1), (float('inf'), 12, 1),
    (-.1, 12, 1), (1.01, 12, 1), (.5, 8, 1), (.5, 12, 2), (.5, 16, 1)])
def test_unknown_fuel_blocks_are_unchanged(value, size, version):
    b = car_save()
    key = g.read(b)['vehicles'][0]['key']
    b = with_raw(b, block(raw_record(b, key), value, size, version))
    assert g.apply(b, {'refuelAll': True}) == (b, [])
    assert g.read(b)['fuel']['skipped'] == 1


@pytest.mark.parametrize('damage', ['crc', 'duplicate', 'duplicate_tag', 'duplicate_words', 'truncated'])
def test_bad_records_skipped(damage):
    b = car_save()
    if damage in ('crc', 'duplicate'):
        def edit(recs):
            if damage == 'crc':
                recs[0][g.K_REC_CRC] ^= 1
            else:
                recs.append(recs[0].copy())
        b = edit_records(b, edit)
    else:
        key = g.read(b)['vehicles'][0]['key']
        raw = raw_record(b, key)
        if damage in ('duplicate_tag', 'duplicate_words'):
            tag = 5 if damage == 'duplicate_tag' else 1
            raw = block(raw, extra=struct.pack('<III', tag, 12, 1) + fuel.EMPTY_STATE)
        else:
            raw = raw[:-1]
        b = with_raw(b, raw)
    assert g.apply(b, {'refuelAll': True}) == (b, [])
    assert g.read(b)['fuel']['skipped'] == 1


def test_shared_inventory_reference_and_unowned_record_are_never_touched():
    b = car_save()
    s = fl.Save(b)
    v = g._view(s.text(g.SEC_INV))
    recs = fl.payload(s.text(g.SEC_VEH), g.SEC_VEH)[g.K_RECORDS]
    row = v['vehicles'][0]
    v['invs'].append({g.K_VEH: {g.V_KEY: {'$data': [row['cols'][g.V_KEY]]}}})
    assert fuel.states(v, recs)[row['guid']]['why'] == 'shared'
    v['vehicles'] = []
    assert fuel.states(v, recs) == {}


def test_bicycle_skipped_remove_before_refill_and_empty_noop():
    b = car_save('43779c54')
    assert g.apply(b, {'refuelAll': True}) == (b, [])
    assert g.read(b)['vehicles'][0]['fuel']['why'] == 'no_tank'
    b = car_save()
    key = g.read(b)['vehicles'][0]['key']
    removed, log = g.apply(b, {'remove': [key], 'refuelAll': True})
    assert not g.read(removed)['vehicles']
    assert not any(x.get('step') == 'fuel' for x in log)
    assert g.apply(empty_garage(), {'refuelAll': True}) == (empty_garage(), [])
