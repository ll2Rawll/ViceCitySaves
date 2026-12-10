#!/usr/bin/env python3
"""Inspect a decrypted JSAV for candidate vehicle protection fields. Never writes a save.

Field names come from the pinned b930 schema in docs/VEHICLE-VALUES-RESEARCH.md.
Their presence is a research lead, not proof of gameplay effects or persistence.
Reports omit account IDs, plates, positions and raw records.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
import featurelib as fl
import garage as g

GARAGES = 0x72194FCC
SAFEHOUSES = '$0x58daf7c3'
SAVED_VEHICLES = '$0x26533c8a'
MODEL = '$0x55f7497a'
USED = '$0x6531ddc5'
PROOFS = {
    'bNotDamagedByBullets': '$0x8e3df16a',
    'bNotDamagedByFlames': '$0x2e725673',
    'bIgnoresExplosions': '$0x7638481c',
    'bNotDamagedByCollisions': '$0x57d4ed88',
    'bNotDamagedByMelee': '$0x8f7a9ad0',
    'bTyresDontBurst': '$0x23d3a43f',
}


def _boolean(record, key):
    if key not in record:
        return {'state': 'missing'}
    if type(record[key]) is not bool:
        return {'state': 'invalid_type'}
    return {'state': 'present', 'value': record[key]}


def _no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON key')
        result[key] = value
    return result


def _payload(save, sec_hash):
    matches = [i for i, entry in enumerate(save.ents) if entry[0] == sec_hash]
    if not matches:
        return 'absent', None
    if len(matches) != 1:
        return 'unrecognized', None
    try:
        root = json.loads(save.secs[matches[0]], object_pairs_hook=_no_duplicate_keys)
        payload = root[fl.CODE][fl.key(sec_hash)]
    except (ValueError, TypeError, KeyError):
        return 'unrecognized', None
    if not isinstance(payload, dict):
        return 'unrecognized', None
    return 'present', payload


def _garages(save):
    state, payload = _payload(save, GARAGES)
    report = {'section': '72194fcc', 'state': state, 'records': [], 'issues': []}
    if state != 'present':
        return report
    houses = payload.get(SAFEHOUSES)
    if not isinstance(houses, list):
        report['state'] = 'unrecognized'
        report['issues'].append('SafeHouses is missing or is not an array')
        return report
    report['safehouse_count'] = len(houses)
    for hi, house in enumerate(houses):
        vehicles = house.get(SAVED_VEHICLES) if isinstance(house, dict) else None
        if not isinstance(vehicles, list):
            report['issues'].append(f'SafeHouses[{hi}].VehiclesSavedInThisSafeHouse is missing or is not an array')
            continue
        for vi, vehicle in enumerate(vehicles):
            if not isinstance(vehicle, dict):
                report['issues'].append(f'SafeHouses[{hi}].VehiclesSavedInThisSafeHouse[{vi}] is not an object')
                continue
            proofs = {name: _boolean(vehicle, key) for name, key in PROOFS.items()}
            pointer = f'/{fl.CODE}/{fl.key(GARAGES)}/{SAFEHOUSES}/{hi}/{SAVED_VEHICLES}/{vi}'
            row = {'safehouse_index': hi, 'vehicle_index': vi,
                   'used': _boolean(vehicle, USED), 'proofs': proofs,
                   'json_pointer': pointer,
                   'proof_locations': {name: f'{pointer}/{key}' for name, key in PROOFS.items()
                                       if key in vehicle},
                   'all_six_boolean_fields_present': all(v['state'] == 'present' for v in proofs.values())}
            model = vehicle.get(MODEL)
            if type(model) is int and 0 <= model <= 0xffffffff:
                row['model_hash'] = f'{model:08x}'
            report['records'].append(row)
    report['candidate_record_count'] = len(report['records'])
    if report['issues']:
        report['state'] = 'partial'
    return report


def _inventory_vehicles(save):
    state, payload = _payload(save, g.SEC_VEH)
    report = {'section': '7e56d644', 'state': state,
              'protection_mapping_verified': False}
    if state != 'present':
        return report
    records = payload.get(g.K_RECORDS)
    if not isinstance(records, list):
        report['state'] = 'unrecognized'
        return report
    layouts, patterns = Counter(), Counter()
    for record in records:
        try:
            raw = g._record_raw(record)
            plate = g.record_plate(raw)
            words = g.record_words(raw)
        except (fl.FeatureError, ValueError, TypeError, KeyError, struct.error):
            plate, words = None, None
        if plate is None or words is None:
            layouts['unrecognized'] += 1
            continue
        layouts[plate[0]] += 1
        patterns[tuple((tag, size, flag) for tag, _, size, flag in g.record_tlvs(raw))] += 1
    report.update(record_count=len(records), layouts=dict(layouts),
                  trailing_tlv_patterns=[{'fields': [{'tag': tag, 'length': size, 'flag': flag}
                                                    for tag, size, flag in pattern], 'count': count}
                                         for pattern, count in sorted(patterns.items())])
    return report


def audit_bytes(raw):
    """Return observations only; no reconstruction, editing or file output."""
    if len(raw) < 16 or raw[:4] != b'JSAV':
        raise ValueError('Expected a decrypted JSAV file; encrypted containers are not supported.')
    count = sum(struct.unpack_from('<II', raw, 8))
    table_end = 16 + 20 * count
    if not count or table_end > len(raw):
        raise ValueError('Invalid JSAV section table.')
    end = table_end
    for i in range(count):
        _, _, _, offset, size = struct.unpack_from('<IIIII', raw, 16 + 20 * i)
        if not size or offset < end or offset + size > len(raw):
            raise ValueError('Invalid JSAV section bounds.')
        end = offset + size
    save = fl.Save(raw)
    return {
        'report_version': 1,
        'scope': 'Read-only field inspection; no game behavior or save-to-runtime mapping verified.',
        'gameplay_verified': False,
        'garages': _garages(save),
        'inventory_vehicles': _inventory_vehicles(save),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('save', type=Path, help='decrypted JSAV file, read only')
    args = parser.parse_args()
    try:
        report = audit_bytes(args.save.read_bytes())
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f'Cannot inspect save: {exc}\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
