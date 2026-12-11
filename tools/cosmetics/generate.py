"""Build optional cosmetic experiments using synthetic saves only.

    python tools/cosmetics/generate.py [--check]

The three word/item/slot mappings are documented in docs/TEMPESTA-COSMETICS.md.
This checks serialization, NOT the appearance or delivery of a vehicle in game.
It does not modify the built-in presets or an uploaded/player save.
"""
from copy import deepcopy
import json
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
PATTERN_DATA = json.loads(Path(__file__).with_name('pattern-slots.json').read_text())
PATTERNS = frozenset(word for words in PATTERN_DATA['patterns'].values()
                     for word in (words[i:i + 8] for i in range(0, len(words), 8)))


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


def with_cyberlines(car):
    """Pattern-only experiment on the clean templates produced by builds().

    Replace only group 46268fee. Preserve paint, ordinary livery, all other
    parts and all inventory rows. This does NOT reproduce the donor's whole
    shop transaction, nor support arbitrary edited saves with bought pattern
    entries. Factory patterns can exist without ordinary livery entries.
    """
    original = vs.check_car(car)
    result = deepcopy(original)
    chosen = PATTERN_DATA['nativeCyberlines7'].get(original['model'], '2f5d8514')
    existing = [word for word in original['words'] if word in PATTERNS]
    if len(existing) > 1:
        raise ValueError('The source has multiple customizable patterns')
    if existing:
        result['words'][result['words'].index(existing[0])] = chosen
    else:
        result['words'].append(chosen)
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


def pattern_builds(pairs, purple=False):
    out = []
    for original, glow in pairs:
        variant = with_cyberlines(with_purple(original) if purple else original)
        title = glow['label'].replace(' / Purple glow', '')
        title += ' / Cyberlines 7' + (' + purple' if purple else '')
        native = original['model'] in PATTERN_DATA['nativeCyberlines7']
        note = ('Catalogue Cyberlines 7; target paint retained. In-game appearance unverified.' if native else
                'Experimental pattern transplant; target paint retained. In-game appearance unverified.')
        if original['model'] in MILITARY:
            note = 'Experimental native base; no delivery alias/Armed selection. Pattern appearance unverified.'
        out.append((original, dict(variant, label=title, note=note)))
    return out


def main():
    base = builds()
    for name, pairs in [('purple-underglow', base),
                        ('cyberlines7-pattern', pattern_builds(base)),
                        ('cyberlines7-purple', pattern_builds(base, purple=True))]:
        path = ROOT / 'extras' / (name + '.sgvehicle.json')
        text = vs.build_file([variant for _, variant in pairs]) + '\n'
        if '--check' in sys.argv:
            if path.read_text() != text:
                raise SystemExit('Regenerate ' + str(path.relative_to(ROOT)))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        print(f'{name}: {len(pairs)} optional imports; gameplay compatibility unverified')


if __name__ == '__main__':
    main()
