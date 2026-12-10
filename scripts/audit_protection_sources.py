#!/usr/bin/env python3
"""Reproduce the static protection audit using public source metadata.

Reads source files only. Does not read, edit, or export a player save, run game
code, or establish that any protection effect works in a game session.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

SOURCES = {
    'structs': {
        'url': 'https://raw.githubusercontent.com/ragetools/vi-natives/a8b349159fd28da7a86da203204b39dc5d92173c/structs/b930.json',
        'sha256': '2a115f2f75e7b0fd64505ede0295a8a8ff74c7bfa99e1e6e5490bc77bdf6ffd0',
    },
    'scripts': {
        'url': 'https://raw.githubusercontent.com/ragetools/vi-data/83e3ab27f58fd6afef54bd1ba0d0a09052468b33/scripts.json',
        'sha256': 'bb5ea33bf953182e9031aa2c25f746fbb21dfdd2205d30e6c8b80c35e0081282',
    },
}
NATIVES = {
    '0x7FB384F8DD8F14DF': 'SET_PLAYER_INVINCIBLE',
    '0x3BD903475A3C78C9': 'SET_ENTITY_INVINCIBLE',
    '0xBD98CF676638B3A1': '_SET_WANTED_SUPPRESSED',
    '0x11DC91E6D75B42D3': 'SET_MAX_WANTED_LEVEL',
    '0x8A9EF83DB9739893': '_SET_FORCE_LAW_IGNORE_PED',
    '0xFB5814D79144F589': 'STAT_SET_CHEAT_IS_ACTIVE',
    '0x9076F4470511F663': 'SET_ENTITY_PROOFS',
    '0x46F179E0F2F92ADD': 'SET_ENTITY_CAN_BE_DAMAGED',
    '0x3CDC5451252F7504': 'SET_POLICE_IGNORE_PLAYER',
}
DRONE_HASHES = {'0x77F08DCA', '0xD934E3EC'}
FUNCTION = re.compile(r'^(?:var\d*|void|int|float|bool) (func_[a-f0-9]+)\(', re.M)


def read_pinned(path, source):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != source['sha256']:
        raise ValueError(f'{path.name}: different source revision; audit pins must be reviewed before updating')
    data = json.loads(raw)
    if data['build'] != 'xboxsx-930':
        raise ValueError('unexpected metadata build')
    return data


def audit(structs_path, scripts_path, decompiled_dir=None):
    structs = read_pinned(structs_path, SOURCES['structs'])['structs']
    programs = read_pinned(scripts_path, SOURCES['scripts'])['programs']
    ped = structs['0x8E1147AE']
    if ped['name'] != 'CPlayerPedSaveStructure':
        raise ValueError('unexpected player save type')
    base = next(v for v in structs.values() if v.get('name') == ped['base'])
    fields = [{k: f.get(k) for k in ('hash', 'name', 'type')} for f in ped['fields']]
    direct_calls = []
    for p in programs:
        calls = {label: p['natives'].get(h, 0) for h, label in NATIVES.items()}
        if p['hash'] in DRONE_HASHES or any(calls.values()):
            direct_calls.append({'hash': p['hash'], 'name': p['name'], 'calls': calls})
    report = {
        'scope': 'Static public source inspection; no physical console or player save tested.',
        'interpretation': 'Direct native-call counts do not include imported or indirect calls and do not identify the target entity.',
        'sources': SOURCES,
        'build': 'xboxsx-930',
        'program_count': len(programs),
        'player_save': {'type': ped['name'], 'base': ped['base'],
                        'base_field_count': len(base['fields']), 'fields': fields,
                        'unresolved_fields': [f for f in fields if f['name'] is None]},
        'native_labels': NATIVES,
        'drone_programs': [p for p in direct_calls if p['hash'] in DRONE_HASHES],
        'direct_call_sites_by_program': direct_calls,
        'save_to_protection_path_verified': False,
        'gameplay_or_reload_verified': False,
    }
    if decompiled_dir:
        files, hits, available = [], [], set()
        for path in sorted(decompiled_dir.glob('prog*_*.c')):
            match = re.fullmatch(r'prog\d+_([0-9a-f]{8})\.c', path.name)
            if not match:
                continue
            available.add('0x' + match[1].upper())
            raw = path.read_bytes()
            text = raw.decode('utf-8')
            files.append({'file': path.name, 'sha256': hashlib.sha256(raw).hexdigest()})
            functions = list(FUNCTION.finditer(text))
            for i, fn in enumerate(functions):
                body = text[fn.start():functions[i + 1].start() if i + 1 < len(functions) else len(text)]
                found = {label: body.count(h + '(') for h, label in NATIVES.items() if h + '(' in body}
                if found:
                    hits.append({'file': path.name, 'function': fn[1],
                                 'line': text.count('\n', 0, fn.start()) + 1,
                                 'calls': found, 'stack_underflow_markers': body.count('stack_underflow')})
        report['decompiled_files'] = files
        report['decompiled_hash_call_sites'] = hits
        report['drone_bodies_missing_from_supplied_dump'] = sorted(DRONE_HASHES - available)
        report['decompiler_limit'] = 'PS5 free-roam dump, partial function recovery; matching hashes do not prove Xbox behavior.'
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--structs', type=Path, required=True)
    parser.add_argument('--scripts', type=Path, required=True)
    parser.add_argument('--decompiled-dir', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    inputs = [args.structs, args.scripts]
    if args.decompiled_dir:
        if not args.decompiled_dir.is_dir():
            parser.error('--decompiled-dir must exist')
        inputs += list(args.decompiled_dir.glob('prog*_*.c'))
    if args.out.resolve() in {p.resolve() for p in inputs}:
        parser.error('output must not overwrite an input')
    try:
        result = audit(args.structs, args.scripts, args.decompiled_dir)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    print(f"Audited {result['program_count']} programs; source report: {args.out}")
    print('No save edit or game-side protection was tested.')


if __name__ == '__main__':
    main()
