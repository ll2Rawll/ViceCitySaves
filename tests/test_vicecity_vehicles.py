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


def test_marshall_wheel_words_replace_banshee_wheels_and_round_trip():
    # Real part metadata: savegarage.dev/assets3d/manifest.json, generated 2026-12-07T19:35:56Z.
    # This checks serialization only; it does not prove wheel size, collision or handling in-game.
    b = empty_garage()
    b, _ = g.apply(b, {'add': [{'model': BANSHEE, 'spot': free_spot(b)}]})
    before, = g.read(b)['vehicles']
    own = ['65930fdf', 'e00aa295']  # this complete Banshee donor's rims and tyres
    donor = ['08eee0a0', 'd651eac4']  # Marshall configuration 0 rims and tyres
    assert set(own) <= set(before['mods']['words'])
    choice = {'mmSwaps': [{'key': before['key'], 'put': donor, 'drop': own}]}
    out, _ = g.apply(b, choice)
    after, = g.read(out)['vehicles']
    assert after['model'] == BANSHEE
    assert set(donor) <= set(after['mods']['words'])
    assert not set(own) & set(after['mods']['words'])
    assert g.apply(out, choice) == (out, [])
    raw = raw_record(out, after['key'])
    assert g.record_set_words(raw, list(g.record_words(raw)))[0] == raw
    undone, _ = g.apply(out, {'mmSwaps': [{'key': before['key'], 'put': own, 'drop': donor}]})
    assert set(g.read(undone)['vehicles'][0]['mods']['words']) == set(before['mods']['words'])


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
