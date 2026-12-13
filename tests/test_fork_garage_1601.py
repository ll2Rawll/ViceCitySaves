"""Synthetic regression tests for ViceCitySaves edits combined with the 1.60.1 garage."""
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_garage_callcar_158 import set_numbers
from test_vehicle_underglow import assert_glow
from test_vicecity_vehicles import BANSHEE, empty_garage, raw_record
import featurelib as fl
import garage as g
import streetbuilds
import vehicleshare as vs
import vehicleunderglow as glow
import vehiclewheels as wheels

BIKE = fl.hexid(g.J('sfb1000'))
FIRST, SECOND = '72254fb4:0', '72254fb4:1'


def test_add_with_auto_spot_studio_mods_glow_and_refill():
    # A studio swap may drop parts from an entire option list. Explicit lighting
    # still needs both the four part words and their matching inventory rows.
    tint = g.J('light_tint_rear_purple_01')
    mudguard = 0x25ca12b1
    bike = {'model': BIKE, 'spot': SECOND, 'spotAuto': True, 'record': 'donor',
            'mods': {'bike_mudguard_f': fl.hexid(mudguard)},
            'mmswap': {'put': [fl.hexid(tint)], 'drop': [fl.hexid(p) for p, _ in glow.PURPLE.values()]},
            'purpleUnderglow': True}
    out, _ = g.apply(empty_garage(), {'experimental': True, 'refuelAll': True,
                                       'add': [bike, {'model': BANSHEE, 'spot': SECOND}]})
    garage = g.read(out)
    cars = {v['spotId']: v for v in garage['vehicles']}
    assert cars[SECOND]['model'] == BANSHEE
    assert cars[FIRST]['model'] == BIKE
    assert_glow(out, cars[FIRST])
    assert {mudguard, tint} <= set(g.record_words(raw_record(out, cars[FIRST]['key'])))
    assert garage['fuel'] == {'ready': 0, 'full': 2, 'skipped': 0}


def test_renumber_keeps_glow_and_refill_attached_to_the_right_records():
    before, _ = g.apply(empty_garage(), {'experimental': True,
                                         'add': [{'model': BIKE, 'spot': s} for s in (FIRST, SECOND)]})
    keys = {v['key'] for v in g.read(before)['vehicles']}
    clash = set_numbers(before, {int(key, 16): 657 for key in keys})
    members = g.read(clash)['numberClashes']['groups'][0]['members']
    target = next(m['key'] for m in members if m['renumber'])
    choice = {'experimental': True, 'renumber': 'all', 'refuelAll': True,
              'underglow': [{'key': target, 'purple': True}]}
    out, _ = g.apply(clash, choice)
    garage = g.read(out)
    assert garage['numberClashes']['count'] == 0
    assert garage['fuel']['full'] == 2
    assert {v['key'] for v in garage['vehicles']} == keys
    for car in garage['vehicles']:
        assert_glow(out, car, expected=car['key'] == target)
    assert g.apply(out, choice) == (out, [])


def test_studio_swap_on_add_cannot_bypass_marshall_wheel_guard():
    bike = {'model': BIKE, 'spot': FIRST, 'record': 'donor', 'purpleUnderglow': True,
            'mmswap': {'put': [fl.hexid(min(wheels.MONSTER_PARTS))]}}
    with pytest.raises(fl.FeatureError, match='wheel_swap_unsafe'):
        g.apply(empty_garage(), {'experimental': True, 'refuelAll': True, 'add': [bike]})


def test_pre_update_custom_build_code_gains_only_its_missing_trunk():
    build = next(b for b in streetbuilds.catalogue()['builds'] if b['id'] == 'cheetah2')
    current, = vs.read({'code': build['code']})
    legacy = dict(current, rows=[r for r in current['rows'] if int(r[1], 16) != g.S_TRUNK])
    assert len(legacy['rows']) == len(current['rows']) - 1
    edit = {'experimental': True, 'shared': [{'code': vs.encode(legacy), 'spot': FIRST}]}
    out, _ = g.apply(empty_garage(), edit)
    car, = g.read(out)['vehicles']
    saved = vs.export(out, car['key'])['car']
    size = g.MODELS[int(build['model'], 16)]['trunk']
    trunk = [fl.hexid(g.TRUNK_ITEM[size]), fl.hexid(g.S_TRUNK), False, 1]
    assert saved == dict(legacy, rows=legacy['rows'] + [trunk])
    assert g.apply(out, edit) == (out, [])
