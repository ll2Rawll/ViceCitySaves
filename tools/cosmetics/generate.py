"""Build optional purple-underglow imports using synthetic saves only.

    python tools/cosmetics/generate.py [--check]

The three word/item/slot mappings are documented in docs/TEMPESTA-COSMETICS.md.
This checks serialization, NOT the appearance or delivery of a vehicle in game.
It does not modify the built-in presets or an uploaded/player save.
"""
from copy import deepcopy
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]
import garage as g
import vehicleshare as vs
import streetbuilds
from test_vicecity_vehicles import empty_garage, free_spot, MILITARY

# Independently checked against both the game-written manual save and autosave.
PURPLE = (
    ('front', 0x3526364f, 0x42b7407e),
    ('back', 0x2ec0e71f, 0x85845214),
    ('side', 0x924557af, 0xdb27eec9),
)
NOTE = 'Experimental purple underglow transfer. Save-format tested; in-game appearance unverified.'


def with_purple(car):
    """Append only the three verified recipes to a clean portable build.

    An existing glow slot is refused: replacing another colour would also need
    its old recipe removed, and this evidence establishes only purple.
    """
    original = vs.check_car(car)
    result = deepcopy(original)
    model = g.MODELS[int(result['model'], 16)]['name']
    for direction, word, item in PURPLE:
        name = 'cmn_lightmod_neonlights_' + direction + '_purple'
        if g.J(name) != word or g.J('vehiclemod_' + name) != item:
            raise ValueError('Purple recipe hash mismatch')
        slot = f'{g.J("slotid_vmod_" + model + "_base_lightmod_neonlight_" + direction):08x}'
        if any(row[1] == slot for row in original['rows']) or f'{word:08x}' in original['words']:
            raise ValueError('The build already contains an underglow entry')
        result['words'].append(f'{word:08x}')
        result['rows'].append([f'{item:08x}', slot, False, 1])
    vs.catalogue_check(result)
    return result


def builds():
    """(Original portable build, purple variant) pairs, without player identity."""
    out = []
    for spec in streetbuilds.catalogue()['builds']:
        original, = vs.read({'code': spec['code']})
        variant = dict(with_purple(original), label=spec['title'] + ' / Purple glow', note=NOTE)
        out.append((original, variant))
    for model in MILITARY:
        before = empty_garage()
        pick = {'model': model, 'spot': free_spot(before)}
        # Native base build. This file format does not carry the military
        # panel's delivery alias or its separate armed-call request.
        save, _ = g.apply(before, {'experimental': True, 'add': [pick]})
        vehicle, = g.read(save)['vehicles']
        original = vs.export(save, vehicle['key'])['car']
        variant = dict(with_purple(original), label=g.model_label(int(model, 16)) + ' / Purple glow (native base)',
                       note='Experimental purple glow. Native base; no delivery alias/Armed selection. Lighting unverified.')
        out.append((original, variant))
    return out


def main():
    cars = [variant for _, variant in builds()]
    path = ROOT / 'extras' / 'purple-underglow.sgvehicle.json'
    text = vs.build_file(cars) + '\n'
    if '--check' in sys.argv:
        if path.read_text() != text:
            raise SystemExit('Regenerate extras/purple-underglow.sgvehicle.json')
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    print(f'{len(cars)} optional purple-underglow imports; no gameplay compatibility claimed')


if __name__ == '__main__':
    main()
