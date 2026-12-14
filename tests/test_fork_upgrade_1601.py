"""Compatibility with the 0.8.4 Xbox export, using only synthetic records and test keys."""
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import synth
import garage
import platforms
import savedit
import xboxsave
from test_platforms import xbox_of
from test_vehicle_underglow import assert_glow
from test_vicecity_vehicles import empty_garage, free_spot
from test_xboxsave import KEYS, SCRIPT, jsav_like, section


def legacy_export():
    code = list(synth.sections(empty_garage()).items())
    script = [(0x1ed95b5e, section(SCRIPT, 0x1ed95b5e, {'unchanged': [4, 5, 6]}))]
    base = jsav_like(code, script)
    add = {'model': '43779c54', 'spot': free_spot(base), 'purpleUnderglow': True}
    edited, _ = savedit.apply(base, {'garage': {'experimental': True, 'add': [add], 'refuelAll': True}})
    return xbox_of(edited, slot='SARC0002')


def test_keep_prior_edits_and_header_when_exporting_an_upgraded_xbox_slot():
    original = legacy_export()
    # Recorded by running legacy_export() with 634b9b9d (ViceCitySaves 0.8.4, Save Garage 1.57).
    assert hashlib.sha256(original).hexdigest() == '6de6b2ef50a479c3804d8ec94afdc5fb47213adc16ab5ee23d5e4dfc3006008f'
    opened, _ = xboxsave.decode(original, KEYS)
    bike, = garage.read(opened)['vehicles']
    assert_glow(opened, bike)
    slot = 'SARC0002'
    assert platforms.make_asav(opened, KEYS, slot, container=original, original=opened) == original
    edit = {'garage': {'experimental': True, 'refuelAll': True, 'add': [
        {'model': '2ef89e46', 'spot': free_spot(opened), 'spotAuto': True}]}}
    changed, _ = savedit.apply(opened, edit)
    exported = platforms.make_asav(changed, KEYS, slot, container=original, original=opened)
    header = xboxsave.parse_header(exported)
    assert (header.slot, header.index, header.checksum_ok) == (slot, 2, True)
    assert header.title == xboxsave.parse_header(original).title
    saved, _ = xboxsave.decode(exported, KEYS)
    assert saved == changed
    assert synth.sections(saved)[0x1ed95b5e] == synth.sections(opened)[0x1ed95b5e]
    inventory = garage.read(saved)
    assert {v['model'] for v in inventory['vehicles']} == {'2ef89e46', '43779c54'}
    retained = next(v for v in inventory['vehicles'] if v['key'] == bike['key'])
    assert retained['spotId'] == bike['spotId']
    assert_glow(saved, retained)
    assert inventory['fuel'] == {'full': 1, 'skipped': 1, 'ready': 0}


def test_161_missions_and_protection_keep_fork_lighting_on_xbox_export():
    """Read chapter progress and combine vehicle changes on an existing Xbox slot."""
    import missions
    import tasks

    code = list(synth.sections(empty_garage()).items())
    history = {tasks.K_RECORDS: [{tasks.K_ID: 0x62131f35, tasks.K_TYPE: 1}]}
    completion = section(SCRIPT, tasks.SEC_COMPLETION, {tasks.SCRIPT_INNER: history})
    start = jsav_like(code, [(tasks.SEC_COMPLETION, completion)])
    slot = 'SARC0002'
    original = xbox_of(start, slot=slot)
    opened, _ = xboxsave.decode(original, KEYS)
    progress = missions.read(opened)
    assert progress['known'] and progress['chapters'][0]['done'] == 1
    assert progress['missions'][0]['done']
    add = {'model': '2189d250', 'spot': free_spot(opened), 'record': 'donor',
           'purpleUnderglow': True, 'bulletproof': 'stack'}
    changed, _ = savedit.apply(opened, {'garage': {'experimental': True, 'add': [add], 'refuelAll': True}})
    exported = platforms.make_asav(changed, KEYS, slot, container=original, original=opened)
    assert xboxsave.parse_header(exported).checksum_ok
    saved, _ = xboxsave.decode(exported, KEYS)
    assert missions.read(saved) == progress
    data = garage.read(saved)
    vehicle, = data['vehicles']
    assert_glow(saved, vehicle)
    assert vehicle['protectionStacked']
    assert data['fuel']['full'] == 1
    reset = {'experimental': True, 'bulletproof': [{'key': vehicle['key'], 'on': False}],
             'underglow': [{'key': vehicle['key'], 'purple': False}]}
    cleared, _ = garage.apply(saved, reset)
    vehicle, = garage.read(cleared)['vehicles']
    assert not vehicle['protection']
    assert_glow(cleared, vehicle, expected=False)
    assert missions.read(cleared) == progress
