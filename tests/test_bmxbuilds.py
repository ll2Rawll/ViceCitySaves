"""Experimental BMX imports: file integrity, donor ownership, and existing guardrails.
No console rendering or gameplay compatibility is established by these tests.
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
import pytest
import featurelib as fl
import garage as g
import vehicleshare as vs
import vehiclewheels as wheels
import garagemods as gm
import streetbuilds
from test_vicecity_vehicles import empty_garage, free_spot, raw_record

BUILDS = [b for b in streetbuilds.catalogue()['builds'] if b.get('family') == 'BMX']


def test_six_distinct_bmx_pairs_without_fake_size_or_performance_claims():
    assert len(BUILDS) == len({b['id'] for b in BUILDS}) == len({b['code'] for b in BUILDS}) == 6
    for build in BUILDS:
        assert build['model'] == '43779c54'
        assert build['tested'] is False and build['experimental'] is True
        assert len(build['merges']) == 2
        rim, tyre = build['merges']
        assert rim['from'] == tyre['from']
        assert (rim['slot'],tyre['slot']) == ('5fbd8e4d','85be39be')
        donor = int(rim['from'],16)
        assert int(rim['part'],16) in wheels.WHEELS[donor]['rims']
        assert int(tyre['part'],16) in wheels.WHEELS[donor]['tyres']
        words = {int(w,16) for w in build['car']['words']}
        assert not words & wheels.MONSTER_PARTS
        assert not words & set(gm.words(gm.LISTS['wheel_rim_size']))
        assert not words & {u['word'] for u in g.UPGRADES.values()}
        assert not words & (set(g.TRACKER_WORDS) | set(g.OMITTED_PARTS))
        assert '13aa41ed' not in build['car']['words']
        assert {rim['part'],tyre['part']} <= set(build['car']['words'])


@pytest.mark.parametrize('build', BUILDS, ids=lambda b:b['id'])
def test_exact_save_export_retry_and_unrelated_sections(build):
    before=empty_garage(); spot=free_spot(before)
    clean, = vs.read({'code':build['code']})
    trial=vs.preview(before,build['car'],{'spot':spot})
    assert not trial['refused'] and not trial['trial'].get('refused')
    choice={'experimental':True,'shared':[{'code':build['code'],'spot':spot}]}
    out, log=g.apply(before,choice)
    car,=g.read(out)['vehicles']
    assert car['model']=='43779c54' and car['item']=='45b721d7'
    assert vs.export(out,car['key'])['car']==clean
    assert g.apply(out,choice)==(out,[])
    raw=raw_record(out,car['key'])
    assert g.record_set_words(raw,list(g.record_words(raw)))[0]==raw
    reference,_=g.apply(before,{'experimental':True,'add':[{'model':'43779c54','spot':spot}]})
    a,b=fl.Save(out),fl.Save(reference)
    assert all(x==y for e,x,y in zip(a.ents,a.secs,b.secs) if e[0] not in {g.SEC_INV,g.SEC_VEH})
    assert log


def test_two_bmx_designs_remain_distinct_and_replacement_stays_explicit():
    b=empty_garage(); spot=free_spot(b)
    b,_=g.apply(b,{'experimental':True,'shared':[{'code':BUILDS[0]['code'],'spot':spot}]})
    with pytest.raises(fl.FeatureError):
        g.apply(b,{'experimental':True,'shared':[{'code':BUILDS[1]['code'],'spot':spot}]})
    b,_=g.apply(b,{'experimental':True,'shared':[{'code':BUILDS[1]['code'],'spot':free_spot(b)}]})
    # 1.57 exports SGV2; older SGV1 collection codes remain importable. Compare the decoded build, not its encoding.
    assert {vs.encode(vs.export(b,c['key'])['car']) for c in g.read(b)['vehicles']} == {vs.encode(vs.decode(x['code'])) for x in BUILDS[:2]}


@pytest.mark.parametrize('part', ['d651eac4','08eee0a0'])
def test_bmx_preset_cannot_smuggle_blocked_marshall_wheels(part):
    b=empty_garage(); car, = vs.read({'code':BUILDS[0]['code']}); car['words'].append(part)
    with pytest.raises(fl.FeatureError, match='wheel_swap_unsafe'):
        g.apply(b,{'experimental':True,'shared':[{'car':car,'spot':free_spot(b)}]})
