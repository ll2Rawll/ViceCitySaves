"""Generate experimental BMX wheel swaps from the pinned 3D catalogue.
Uses synthetic containers; no player save is embedded. See docs/BMX-BUILDS.md.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'engine'), str(ROOT/'tests')]
import garage as g
import vehicleshare as vs
import garagemods as gm
import vehiclewheels as wheels
from test_vicecity_vehicles import empty_garage, free_spot

MODEL = '43779c54'
TYRE_SLOT = '85be39be'
MANIFEST_SHA = '1594edcddcf30d569298857d7c5977c9e744310e5d7a970a376cc018c1a07efa'
PALETTES = {0:'Dark olive', 2:'Red', 3:'Blue', 4:'Silver-grey', 5:'Raspberry', 6:'Deep green'}
# A deliberate two-wheel donor for each build. No four-wheel mesh, engine upgrade,
# arbitrary size token or preview-only scaling is written to the BMX.
DESIGNS = [
    ('bmx-dirt-cult', 'Dirt Cult', 0, '2ef89e46', '9fdfdd32', '6e1dfe0f', 'Sanchez', 'Moto BMX',
     'A dark BMX with matched Sanchez spoke rims and off-road tyres. A tiny dirt-jump frame on a full motorcycle wheel pair.'),
    ('bmx-boardwalk', 'Boardwalk', 4, '0aaa8b43', 'd2d6d515', '9af2cf26', 'Sovereign 107', 'Cruiser BMX',
     'Silver-grey BMX paint, open-spoke Sovereign rims and matching cruiser tyres. A lowrider-inspired wheel transplant with a clean frame.'),
    ('bmx-pink-static', 'Pink Static', 5, '00abb0c0', '63f59c43', '47d52c2d', 'Carbon RS', 'Track BMX',
     'A raspberry BMX on Modern motorcycle rims and Carbon RS tyres. Bright colour and a solid, graphic wheel silhouette.'),
    ('bmx-pit-viper', 'Pit Viper', 6, '2ef89e46', '9fdfdd32', 'c1e02592', 'Sanchez', 'Moto BMX',
     'A deep-green BMX with Random Crossed Spoke rims and Sanchez off-road tyres. Tangled spokes and chunky tread make a deliberate dirt-bike crossover.'),
    ('bmx-blue-hour', 'Blue Hour', 3, '00abb0c0', '33bc8b03', '12b3c1eb', 'Carbon RS', 'Track BMX',
     'A blue BMX wearing Open Sports rims and Carbon RS road tyres. A miniature race-paddock bike built from a matched two-wheel donor.'),
    ('bmx-heavy-metal', 'Heavy Metal', 2, '0aaa8b43', 'd2d6d515', 'bea1316d', 'Sovereign 107', 'Cruiser BMX',
     'A red BMX with Sovereign Notched Cross rims and matching tyres. Heavy cruiser wheels against a thin bicycle frame.'),
]


def generate(manifest):
    raw = manifest.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == MANIFEST_SHA, 'Review a changed asset catalogue before regenerating'
    data = json.loads(raw)
    bmx = data['vehicles'][MODEL]
    source = empty_garage()
    base, _ = g.apply(source, {'experimental':True, 'add':[{'model':MODEL, 'spot':free_spot(source)}]})
    vehicle, = g.read(base)['vehicles']
    base_car = vs.export(base, vehicle['key'])['car']
    result = []
    for id_, title, config, donor, tyre, rim, donor_label, theme, description in DESIGNS:
        c = bmx['configurations'][str(config)]
        d = data['vehicles'][donor]
        assert d['mods'][tyre]['slot'] == TYRE_SLOT and d['mods'][tyre]['pieces']
        assert d['mods'][rim]['slot'] == '5fbd8e4d' and d['mods'][rim]['pieces']
        assert all('@lf_lr' in piece for part in (tyre,rim) for piece in d['mods'][part]['pieces']), 'Require a two-wheel donor mesh'
        assert not wheels.blocked(int(MODEL,16), [int(tyre,16),int(rim,16)])
        own = c['slots'][TYRE_SLOT]
        assert own in c['parts']
        words = [w for w in c['parts'] if int(w,16) not in g.TRACKER_WORDS and int(w,16) not in g.OMITTED_PARTS and w != own]
        words.extend([rim,tyre])
        car = dict(base_car, words=list(dict.fromkeys(words)), preset='00000000', name=['00000000','00000000'])
        vs.catalogue_check(car)
        # Export the bytes written by the ordinary importer, not just an in-memory spec.
        out, _ = g.apply(source, {'experimental':True,'shared':[{'car':car,'spot':free_spot(source)}]})
        saved, = g.read(out)['vehicles']
        exported = vs.export(out, saved['key'])
        assert exported['car'] == car
        result.append({'id':id_, 'title':title, 'family':'BMX', 'theme':theme,
            'model':MODEL, 'label':'BMX', 'class':'Bikes', 'description':description,
            'experimental':True, 'tested':False, 'config':str(config),
            'mods':{}, 'merges':[{'from':donor,'slot':'5fbd8e4d','part':rim},{'from':donor,'slot':TYRE_SLOT,'part':tyre}],
            'performance':['Experimental wheel pair', gm.NAME[int(rim,16)]],
            'parts':[{'slot':'configuration','label':'Frame palette','part':str(config),'name':PALETTES[config]+' (approximate preview)'},
                     {'slot':'tyres','label':'Tyre donor','part':tyre,'name':donor_label+' tyre pair'},
                     {'slot':'rims','label':'Rim donor','part':rim,'name':donor_label+' · '+gm.NAME[int(rim,16)]}],
            'buildNote':'Matched motorcycle wheel transplant. Save/export checked; in-game spawning and handling untested. Donor rims may not replace the BMX’s built-in spokes in-game. No rim-size or handling value is changed.',
            'previewNote':'Fit study using the actual BMX and donor wheel meshes. The viewer aligns wheel centres; it does not prove in-game mounting or clearance. Frame colour is approximate.',
            'code':exported['code']})
    return result


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--check', action='store_true')
    args=parser.parse_args()
    builds=generate(args.manifest)
    content='# Generated by tools/bmxbuilds/generate.py; portable parts only, no player save data.\nimport json\n\nBUILDS = json.loads(r\'\'\'\n'+json.dumps(builds,ensure_ascii=False,indent=2)+'\n\'\'\')\n'
    dest=ROOT/'engine/bmxbuilddata.py'
    if args.check: assert dest.read_text() == content
    else: dest.write_text(content)
    print(f'{len(builds)} experimental BMX wheel builds round-tripped')
