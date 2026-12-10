"""ViceCitySaves motor pool and wheel donor controls. Synthetic saves, not gameplay tests."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import synth
import featurelib as fl
import garage as g
import garagearmed
from test_garage_upgrades import _make_garage_save
from test_vehicles_all_discovered import veh_save

ROOT = Path(__file__).resolve().parents[1]
MILITARY = ('2189d250', '2f03547b', 'fcfcb68b', 'b39b0ae6',
            'd80f4a44', '2ea68690', '45990315', 'a09e15fd')
BANSHEE = 'c1e908d2'


def empty_garage():
    garage, comp = fl.Save(_make_garage_save([])), fl.Save(veh_save())
    return synth.container([(h, garage.text(h)) for h in (g.SEC_INV, g.SEC_VEH)] +
                           [(e[0], d) for e, d in zip(comp.ents, comp.secs)])


def free_spot(b):
    return next(o['id'] for o in g.read(b)['spots'] if o['free'] and not o['experimental'])


def raw_record(b, key):
    records = fl.payload(fl.Save(b).text(g.SEC_VEH), g.SEC_VEH)[g.K_RECORDS]
    return g._record_raw(next(r for r in records if r[g.K_REC_ID] & g.M32 == int(key, 16)))


@pytest.mark.parametrize('model', MILITARY)
def test_every_military_build_keeps_model_and_delivery_alias(model):
    b = empty_garage()
    military = [m for m in g.read(b)['catalogue'] if m['class'] == 'Military']
    assert {m['model'] for m in military} == set(MILITARY)
    meta = next(m for m in military if m['model'] == model)
    assert meta['callable'] and not meta['noRecord']
    pick = {'model': model, 'slotModel': BANSHEE, 'spot': free_spot(b)}
    if meta.get('armed'):
        pick['armed'] = True
    choice = {'experimental': True, 'add': [pick]}
    out, log = g.apply(b, choice)
    car, = g.read(out)['vehicles']
    assert (car['model'], car['slotModel']) == (model, 'Banshee')
    assert car['item'] == fl.hexid(g.MODELS[int(BANSHEE, 16)]['item'])
    raw = raw_record(out, car['key'])
    assert g._record_model(raw) == int(model, 16)
    assert g.record_set_words(raw, list(g.record_words(raw)))[0] == raw  # CRC
    if pick.get('armed'):
        assert set(garagearmed.ARMED[int(model, 16)]['weapons']) <= set(g.record_words(raw))
    assert any(x.get('step') == 'vehicle' for x in log)
    assert g.apply(out, choice) == (out, [])


@pytest.mark.parametrize('model', ['d80f4a44', '2ea68690', '45990315'])
def test_native_special_builds_do_not_need_an_alias(model):
    b = empty_garage()
    out, _ = g.apply(b, {'experimental': True, 'add': [{'model': model, 'spot': free_spot(b)}]})
    car, = g.read(out)['vehicles']
    assert car['model'] == model
    assert car['item'] == fl.hexid(g.MODELS[int(model, 16)]['item'])
    assert g._record_model(raw_record(out, car['key'])) == int(model, 16)


def test_real_catalogue_donor_part_round_trip_preserves_other_sections():
    b = empty_garage()
    b, _ = g.apply(b, {'add': [{'model': BANSHEE, 'spot': free_spot(b)}]})
    before, = g.read(b)['vehicles']
    # A known Ganado bumper, not a fabricated monster-wheel hash.
    donor = g.partswap_catalogue(BANSHEE, fl.hexid(g.J('ganado')))
    part = next(p['part'] for p in donor['parts'] if p['slot'] == 'bumper_f')
    choice = {'mmSwaps': [{'key': before['key'], 'put': [part]}]}
    out, log = g.apply(b, choice)
    after, = g.read(out)['vehicles']
    assert part in after['mods']['words']
    s0, s1 = fl.Save(b), fl.Save(out)
    assert {e[0] for e, a, c in zip(s0.ents, s0.secs, s1.secs) if a != c} == {g.SEC_VEH}
    raw = raw_record(out, after['key'])
    assert g.record_set_words(raw, list(g.record_words(raw)))[0] == raw
    assert log[0]['experimental'] and not log[0]['tested']
    assert g.apply(out, choice) == (out, [])
    undone, _ = g.apply(out, {'mmSwaps': [{'key': before['key'], 'drop': [part]}]})
    assert g.read(undone)['vehicles'][0]['mods']['words'] == before['mods']['words']


def affected_wheels_fixture(b):
    """Reproduce the old writer's bytes without going through the new guard."""
    car, = g.read(b)['vehicles']
    save = fl.Save(b)
    payload = fl.payload(save.text(g.SEC_VEH), g.SEC_VEH)
    record = next(r for r in payload[g.K_RECORDS] if r[g.K_REC_ID] & g.M32 == int(car['key'], 16))
    words = [w for w in g.record_words(g._record_raw(record)) if w not in {0x65930fdf, 0xe00aa295}]
    raw, crc = g.record_set_words(g._record_raw(record), words + [0x08eee0a0, 0xd651eac4])
    record[g.K_REC_BYTES] = {'$content': 'char_array', '$data': list(raw)}
    record[g.K_REC_CRC] = crc
    save.set_text(g.SEC_VEH, synth.code_section(g.SEC_VEH, payload))
    return save.build()


@pytest.mark.parametrize('part', ['08eee0a0', '1979189d', '1ad78475', '66a19d20', '8a20641d', 'd651eac4'])
@pytest.mark.parametrize('route', ['mmSwaps', 'partSwaps', 'force'])
def test_monster_meshes_cannot_be_written_through_any_swap_route(part, route):
    b = empty_garage()
    b, _ = g.apply(b, {'add': [{'model': BANSHEE, 'spot': free_spot(b)}]})
    car, = g.read(b)['vehicles']
    choice = {route: [{'key': car['key'], 'put': [part]}]}
    if route == 'force':
        choice = {'experimental': True, 'mods': [{'key': car['key'], 'set': {'rims': part}, 'force': True}]}
    with pytest.raises(fl.FeatureError, match='wheel_swap_unsafe'):
        g.apply(b, choice)
    assert not set(['08eee0a0', 'd651eac4']) & set(car['mods']['words'])


def test_affected_car_can_restore_its_own_wheels_without_losing_other_edits():
    b = empty_garage()
    b, _ = g.apply(b, {'add': [{'model': BANSHEE, 'spot': free_spot(b)}]})
    car, = g.read(b)['vehicles']
    bumper = next(p['part'] for p in g.partswap_catalogue(BANSHEE, fl.hexid(g.J('ganado')))['parts'] if p['slot'] == 'bumper_f')
    b, _ = g.apply(b, {'mmSwaps': [{'key': car['key'], 'put': [bumper]}]})
    damaged = affected_wheels_fixture(b)
    affected, = g.read(damaged)['vehicles']
    repair = affected['mods']['wheelRepair']
    assert repair['available']
    assert set(repair['put']) == {'65930fdf', 'e00aa295'}
    assert set(repair['detected']) == {'08eee0a0', 'd651eac4'}
    choice = {'mmSwaps': [{'key': affected['key'], 'put': repair['put'], 'drop': repair['drop']}]}
    repaired, _ = g.apply(damaged, choice)
    after, = g.read(repaired)['vehicles']
    assert after['mods']['wheelRepair'] is None
    assert set(after['mods']['words']) == set(g.read(b)['vehicles'][0]['mods']['words'])
    assert bumper in after['mods']['words']
    assert g.apply(repaired, choice) == (repaired, [])
    s0, s1 = fl.Save(damaged), fl.Save(repaired)
    assert {e[0] for e, a, c in zip(s0.ents, s0.secs, s1.secs) if a != c} == {g.SEC_VEH}
    raw = raw_record(repaired, after['key'])
    assert g.record_set_words(raw, list(g.record_words(raw)))[0] == raw
    with pytest.raises(fl.FeatureError, match='wheel_swap_unsafe'):
        g._check_new_wheel_transplants(b, damaged)


def test_native_marshall_and_supported_shared_wheels_remain_allowed():
    import vehiclewheels as wheels
    b = empty_garage()
    b, _ = g.apply(b, {'experimental': True, 'add': [{'model': '49863e9c', 'spot': free_spot(b)}]})
    car, = g.read(b)['vehicles']
    assert car['mods']['wheelRepair'] is None
    assert not wheels.blocked(wheels.MARSHALL, wheels.MONSTER_PARTS)
    for model in wheels.WHEELS:
        assert not wheels.blocked(model, wheels.own(model))
    for part in wheels.MONSTER_PARTS:
        with pytest.raises(fl.FeatureError, match='wheel_swap_unsafe'):
            g._check_partswap(int(BANSHEE, 16), [('rims', part)])
    assert wheels.defaults(0x12345678, []) is None


def test_wheel_picker_includes_config_only_tyres_and_filters_invalid_parts():
    # Deliberately synthetic asset manifest. It tests selection/assembly, not game fitment.
    manifest = {'format': 'save-garage-web3d/1',
        'mod_slots': {'11111111': 'rims', '22222222': 'tyres', '33333333': 'bumper_f'},
        'vehicles': {'aaaaaaaa': {
            'body': [{'file': 'body.glb'}],
            'pieces': {
                'rim': {'file': 'rim.glb', 'role': 'wheel', 'part': 'aaa00001'},
                'tyre': {'file': 'tyre.glb', 'role': 'wheel', 'part': 'aaa00002'},
                'bumper': {'file': 'bumper.glb', 'role': 'part', 'part': 'aaa00003'},
                'guarded': {'file': 'bad.glb', 'role': 'wheel', 'part': '41c9fac3'}},
            'mods': {
                'aaa00001': {'slot': '11111111', 'pieces': ['rim']},
                'aaa00003': {'slot': '33333333', 'pieces': ['bumper']},
                'aaa00004': {'slot': '22222222', 'pieces': []},
                '41c9fac3': {'slot': '11111111', 'pieces': ['guarded']}},
            'configurations': {'0': {'parts': ['aaa00001', 'aaa00002'],
                'pieces': ['rim', 'tyre'], 'slots': {'11111111': 'aaa00001', '22222222': 'aaa00002'}}}}}}
    script = f"""const G = await import({json.dumps((ROOT / 'ui/garage3d.js').as_uri())});
const d = G.readGarage({json.dumps(manifest)}, 'https://example.test/').aaaaaaaa;
console.log(JSON.stringify(G.wheelDonorSlots(d)));"""
    result = subprocess.run(['node', '--input-type=module', '-e', script], capture_output=True, text=True, check=True)
    assert {r['slot']: r['parts'] for r in json.loads(result.stdout)} == {
        '11111111': ['aaa00001'], '22222222': ['aaa00002']}


def test_recovery_clears_stale_wheel_drafts_but_keeps_unrelated_picks():
    b = empty_garage()
    b, _ = g.apply(b, {'add': [{'model': BANSHEE, 'spot': free_spot(b)}]})
    data = g.read(b)
    script = r'''
const assert = require('node:assert/strict');
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const G = JSON.parse(require('node:fs').readFileSync(0, 'utf8')), v = G.vehicles[0], key = v.key;
const S = {garage: {save: G}};
const draft = {mm: {}, mods: {}, swaps: {}};
const gaDraft = () => draft, gaTidy = () => {}, gaRender = () => {}, toast = () => {};
const code = js.slice(js.indexOf('  function gaWheelRisk('), js.indexOf('  // Segmented sub-navigation bar inside Garage'));
eval(code + `
  assert.equal(gaWheelRisk('save', v), false);
  draft.mm[key] = {saved: {clean: true, saved: true, put: ['08eee0a0', 'd651eac4', '12345678'], drop: ['65930fdf', 'e00aa295', '12345679']}};
  draft.mods[key] = {rims: '08eee0a0', bumper_f: '23456789'};
  assert.equal(gaWheelRisk('save', v), true);
  gaRestoreWheels('save', key);
  assert.equal(gaWheelRisk('save', v), false);
  assert.deepEqual(draft.mm[key].saved.put, ['12345678']);
  assert.deepEqual(draft.mm[key].saved.drop, ['12345679']);
  assert.deepEqual(draft.mods[key], {bumper_f: '23456789'});
  assert.deepEqual(draft.mm[key].wheelRepair.put, ['65930fdf', 'e00aa295']);
  // Already-written foreign wheels are accounted for until the repair is staged.
  draft.mm[key] = {};
  v.mods.words.push('08eee0a0', 'd651eac4');
  assert.equal(gaWheelRisk('save', v), true);
  v.mods.wheelRestore.drop.push('08eee0a0', 'd651eac4');
  gaRestoreWheels('save', key);
  assert.equal(gaWheelRisk('save', v), false);
`);
'''
    result = subprocess.run(['node', '-e', script, str(ROOT / 'ui/app.js')], input=json.dumps({k: data[k] for k in ('vehicles', 'wheelPolicy')}), capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
