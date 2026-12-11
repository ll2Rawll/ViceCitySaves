"""Read-only, anonymous part comparison for a pair of decrypted Tempesta saves.

Inputs are data: the optional upstream Python paint table is parsed with
ast.literal_eval, never imported or executed. Output excludes save identities,
plates, account fields, positions and vehicle record bytes.
"""
import argparse
import ast
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'engine'))
import featurelib as fl
import garage as g
import garagemods as gm
import vehicleshare_data as vd

TEMPESTA = 0x1044926f
PATTERN = '46268fee'
EXTRA = {
    'cmn_statmod_induction_turbo_3': 'performance',
    'cmn_mf_int_layout_full_mat_fill_shop_03': 'interior',
    **{'cmn_wearstate_' + n + '_clean': 'wear' for n in
       ('bodywork', 'interior', 'exhaust', 'wheels', 'tires', 'engine')},
    **{'cmn_lightmod_neonlights_' + n + '_purple': 'underglow' for n in ('front', 'back', 'side')},
}


def vehicles(path):
    save = fl.Save(Path(path).read_bytes())
    view = g._view(save.text(g.SEC_INV))
    context = g._context(save, view)
    result = []
    for row in view['vehicles']:
        record = context['records'].get(row['cols'][g.V_KEY] & g.M32)
        raw = g._record_raw(record) if record else None
        if raw is None:
            continue
        result.append({'model': g._record_model(raw),
                       'words': [f'{w:08x}' for w in g.record_words(raw)],
                       'rows': [{'item': f'{r["item"] & g.M32:08x}', 'slot': f'{r["slot"] & g.M32:08x}'}
                                for r in view['kids'].get(row['guid'], [])],
                       '_identity': (row['guid'], row['cols'][g.V_SERIAL], row['cols'][g.V_KEY])})
    return result


def category(slots, internal):
    if internal in EXTRA:
        return EXTRA[internal]
    if PATTERN in slots:
        return 'customizable_pattern'
    if 'livery' in slots:
        return 'ordinary_livery'
    if 'body_paint_finish' in slots:
        return 'paint_finish'
    if any(s in ('rims', 'tyres', 'tyre_presets', 'tyres_sidewall_sticker') or
           s.startswith(('wheel_', 'rims_', 'tyres_', 'respray_wheel_')) for s in slots):
        return 'wheels'
    if any(s in ('engine', 'transmission', 'boost', 'induction', 'suspension') for s in slots):
        return 'performance'
    if any(s in ('steering', 'seats') or s.startswith(('seat_', 'interior_', 'respray_int_')) for s in slots):
        return 'interior'
    if any(s in ('wear', 'dirt') or s.startswith('wear_') for s in slots):
        return 'wear'
    if any(s in gm.LABELS for s in slots):
        return 'body_or_other_known_mod'
    return 'unresolved'


def compare(before, after, others, studio, paint=None, manifest=None):
    old, new = ([c for c in vehicles(path) if c['model'] == TEMPESTA] for path in (before, after))
    if len(old) != 1 or len(new) != 1 or old[0]['_identity'] != new[0]['_identity']:
        raise ValueError('Expected the same single Tempesta in both saves')
    old, new = old[0], new[0]
    source_bytes = Path(studio).read_bytes()
    source = json.loads(source_bytes)
    slots = defaultdict(set)
    for car in source['cars'].values():
        for slot, words in car['o'].items():
            for word in words:
                slots[word].add(slot)
    for model in gm.MODS:
        for slot, data in gm.slots(model).items():
            for word in data['options']:
                slots[f'{word:08x}'].add(slot)
    for word, slot in gm.LOOSE_SLOT.items():
        slots[f'{word:08x}'].add(slot)
    if paint:
        for node in ast.parse(Path(paint).read_text()).body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'FINISHES'
                                                   for t in node.targets):
                for data in ast.literal_eval(node.value).values():
                    for word in data['parts']:
                        slots[f'{word:08x}'].add('body_paint_finish')
    internal = {f'{g.J(name):08x}': name for name in EXTRA}
    other_words, other_items = defaultdict(set), defaultdict(set)
    for path in dict.fromkeys([before, after, *others]):
        for car in vehicles(path):
            if car['model'] == TEMPESTA:
                continue
            model = g.MODELS.get(car['model'], {}).get('name', f'{car["model"]:08x}')
            for word in car['words']:
                other_words[word].add(model)
            for row in car['rows']:
                other_items[row['item']].add(model)
    added = []
    for word in sorted(set(new['words']) - set(old['words'])):
        added.append({'part': word, 'category': category(slots[word], internal.get(word)),
                      'name': source['names'].get(word) or gm.NAME.get(int(word, 16)) or internal.get(word),
                      'slots': sorted(slots[word]), 'otherModelCount': len(other_words[word])})
    suffixes = set(vd.SUFFIXES) | set(gm.LABELS) | set(source['slots'].values()) | {
        'lightmod_neonlight_front', 'lightmod_neonlight_back', 'lightmod_neonlight_side',
        'manufacturer_wheel_layouts', 'manufacturer_interior_layout_full', 'induction', 'interior_rollcage'}
    named_slots = {f'{g.J("slotid_vmod_tempesta_base_" + s):08x}': s for s in suffixes}
    item_parts = {f'{item:08x}': f'{word:08x}' for word, item in gm.ITEM.items()}
    for name in EXTRA:
        item_parts[f'{g.J("vehiclemod_" + name):08x}'] = f'{g.J(name):08x}'
    rows = [dict(row, slotName=named_slots.get(row['slot']), part=item_parts.get(row['item']),
                 otherModelCount=len(other_items[row['item']])) for row in new['rows'] if row not in old['rows']]
    unique = [p for p in added if not p['otherModelCount']]
    unrelated = [p for p in unique if p['category'] not in
                 ('customizable_pattern', 'ordinary_livery', 'unresolved', 'paint_finish')]
    factory = []
    manifest_hash = None
    if manifest:
        content = Path(manifest).read_bytes()
        manifest_hash = hashlib.sha256(content).hexdigest()
        model = json.loads(content)['vehicles']['1044926f']
        pattern_parts = set(source['cars']['1044926f']['o'][PATTERN])
        ordinary_parts = set(gm.words(gm.LOOSE['livery'])) | set(gm.slots(TEMPESTA)['livery']['options'])
        for config, data in model['configurations'].items():
            patterns = sorted(pattern_parts & set(data['parts']))
            if patterns:
                factory.append({'configuration': config, 'patterns': patterns,
                                'ordinaryLiveryParts': [p for p in data['parts'] if int(p, 16) in ordinary_parts]})
    return {'scope': 'Part identity elimination; shared values may still be visual dependencies.',
            'sameVehicle': True, 'catalogueSha256': hashlib.sha256(source_bytes).hexdigest(),
            'counts': {'addedParts': len(added), 'removedParts': len(set(old['words']) - set(new['words'])),
                       'alsoOnOtherModels': len(added) - len(unique), 'remainingAfterSharingCheck': len(unique),
                       'knownUnrelatedAmongRemaining': len(unrelated),
                       'unresolvedAmongRemaining': sum(p['category'] == 'unresolved' for p in unique),
                       'addedRows': len(rows)},
            'categories': dict(sorted(Counter(p['category'] for p in added).items())),
            'addedParts': added, 'addedRows': rows,
            'manifestSha256': manifest_hash, 'factoryPatternExamples': factory,
            'unresolvedUniqueParts': [p['part'] for p in unique if p['category'] == 'unresolved']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before')
    parser.add_argument('after')
    parser.add_argument('--compare', nargs='*', default=[])
    parser.add_argument('--catalogue', required=True)
    parser.add_argument('--paint-catalogue')
    parser.add_argument('--manifest')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    report = compare(args.before, args.after, args.compare, args.catalogue, args.paint_catalogue, args.manifest)
    args.out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report['counts']))


if __name__ == '__main__':
    main()
