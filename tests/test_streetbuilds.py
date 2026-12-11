"""Curated cars: real writer/portable import round trips on synthetic containers.
These checks establish saved structure, not console delivery, speed or invulnerability.
"""
from copy import deepcopy
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
import pytest
import featurelib as fl
import garage as g
import garagemods as gm
import vehicleshare as vs
import streetbuilds
from test_vicecity_vehicles import empty_garage, free_spot, raw_record

BUILDS = [b for b in streetbuilds.catalogue()['builds'] if b.get('family') != 'BMX']


def test_collection_covers_every_supercar_and_twenty_distinct_models():
    assert len(BUILDS) == len({b['id'] for b in BUILDS}) == len({b['model'] for b in BUILDS}) == 20
    assert {int(b['model'],16) for b in BUILDS if b['class']=='Supercars'} == {h for h,m in g.MODELS.items() if m['class']=='Supercars'}
    assert sum(b['class']=='Sports' for b in BUILDS) == 11
    assert not streetbuilds.catalogue()['tested']
    changed = streetbuilds.catalogue(); changed['builds'][0]['car']['words'].clear()
    assert streetbuilds.catalogue()['builds'][0]['car']['words']


@pytest.mark.parametrize('build', BUILDS, ids=lambda b:b['id'])
def test_every_build_survives_import_export_and_keeps_unrelated_sections(build):
    before = empty_garage()
    target = free_spot(before)
    choice = {'experimental':True,'shared':[{'code':build['code'],'spot':target}]}
    trial = vs.preview(before, build['car'], {'spot':target})
    assert not trial['refused'] and not trial['trial'].get('refused')
    out, log = g.apply(before, choice)
    car, = g.read(out)['vehicles']
    exported = vs.export(out,car['key'])['car']
    clean, = vs.read({'code':build['code']})
    assert exported == clean
    assert g.apply(out, choice) == (out, [])  # an identical retry does not duplicate the car
    s1 = fl.Save(out)
    # Ownership/compendium changes must match an ordinary add of this same model.
    stock, _ = g.apply(before, {'experimental':True,'add':[{'model':build['model'],'spot':target}]})
    reference = fl.Save(stock)
    assert all(a == b for e,a,b in zip(s1.ents,s1.secs,reference.secs) if e[0] not in {g.SEC_INV,g.SEC_VEH})
    raw = raw_record(out,car['key'])
    assert g._record_model(raw) == int(build['model'],16)
    assert g.record_set_words(raw,list(g.record_words(raw)))[0] == raw
    assert not set(g.record_words(raw)) & set(g.TRACKER_WORDS)
    assert log and car['plate'] == clean['plate'].strip()
    for slot, part in build['mods'].items():
        assert car['mods']['slots'][slot]['part'] == part


@pytest.mark.parametrize('build', BUILDS, ids=lambda b:b['id'])
def test_performance_and_visual_choices_are_model_specific(build):
    mh = int(build['model'],16); slots=gm.slots(mh); mods=build['mods']
    words = {int(p,16) for p in build['car']['words']}
    assert all(int(p,16) in slots[s]['options'] for s,p in mods.items())
    if 'engine' in slots:
        assert gm.NAME[int(mods['engine'],16)] == 'Engine Upgrade Stage 4'
    else: assert 'engine' not in mods
    assert gm.NAME[int(mods['transmission'],16)] == 'Transmission Upgrade Level 3'
    if build['id']=='neon':
        assert gm.NAME[int(mods['boost'],16)]=='KERS Boost'
        assert not words & {g.UPGRADES[k]['word'] for k in ('turbo','nitrous')}
        assert 'exhaust' not in mods
    else:
        assert words >= {g.UPGRADES[k]['word'] for k in ('turbo','nitrous','transmission')}
    stock=set(g._build_words(g._donor(mh,False)))
    wheel_slots=g._slot_words(mh,stock)
    got=g._slot_words(mh,words)
    for sl in ('tyres','wheel_rim_size'):
        assert set(got.get(sl,[])) == set(wheel_slots.get(sl,[]))
    assert not {'d651eac4','08eee0a0'} & set(build['car']['words'])
    assert build['stock']['bodyHealth']==1000


def test_occupied_spot_requires_explicit_replacement():
    before=empty_garage();spot=free_spot(before)
    first,_=g.apply(before,{'shared':[{'code':BUILDS[0]['code'],'spot':spot}],'experimental':True})
    with pytest.raises(fl.FeatureError):
        g.apply(first,{'shared':[{'code':BUILDS[1]['code'],'spot':spot}],'experimental':True})
    replaced,_=g.apply(first,{'shared':[{'code':BUILDS[1]['code'],'replace':spot}],'experimental':True})
    cars=g.read(replaced)['vehicles'];assert len(cars)==1 and cars[0]['model']==BUILDS[1]['model']


def test_corrupt_or_foreign_part_cannot_bypass_import_validation():
    b=empty_garage();car=deepcopy(BUILDS[0]['car']);car['words'].append('d651eac4')
    with pytest.raises(fl.FeatureError):
        g.apply(b,{'shared':[{'car':car,'spot':free_spot(b)}],'experimental':True})
    bad=BUILDS[0]['code'][:-3]+'xyz'
    with pytest.raises(fl.FeatureError): vs.read({'code':bad})
