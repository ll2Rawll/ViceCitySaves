#!/usr/bin/env python3
"""Audit the pinned upstream runtime and reviewed fork changes, without Git or network.

Hashes prove file identity; retained definitions catch accidental deletion in forked
Python modules. Behavioral compatibility is separately tested by the regression suite.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(data, name):
    # Git checks these scripts out with CRLF on Windows. Other runtime files use
    # LF or -text in .gitattributes, including byte-identical vendored libraries.
    if Path(name).suffix in ('.bat', '.cmd', '.ps1'):
        data = data.replace(b'\r\n', b'\n')
    return hashlib.sha256(data).hexdigest()


def definitions(data):
    result = []
    def visit(body, prefix=''):
        for node in body:
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                result.append(prefix + node.name)
                if isinstance(node, ast.ClassDef):
                    visit(node.body, prefix + node.name + '.')
    visit(ast.parse(data).body)
    return sorted(result)


def engine_modules(root):
    result = []
    for p in sorted((root / 'engine').rglob('*.py')):
        if '__pycache__' in p.parts or p.name == 'main.py':
            continue
        parts = list(p.relative_to(root / 'engine').with_suffix('').parts)
        if parts[0] == 'workers':
            parts = parts[1:]
        if parts[-1] == '__init__':
            parts = parts[:-1]
        if parts:
            result.append('.'.join(parts))
    return sorted(set(result))


def audit(root=ROOT):
    root = Path(root)
    policy = root / 'packaging' / 'upstream'
    metadata = json.loads((root / 'VICECITYSAVES.json').read_text('utf-8'))
    baseline = json.loads((policy / f"save-garage-{metadata['upstreamVersion']}.json").read_text('utf-8'))
    reviewed = json.loads((policy / 'reviewed-changes.json').read_text('utf-8'))
    assert metadata['upstream'] == baseline['source']
    assert metadata['upstreamCommit'] == baseline['commit']
    assert metadata['upstreamVersion'] == baseline['version']
    errors, unchanged, modified, inventory = [], [], [], {}
    for name, entry in baseline['files'].items():
        path = root / name
        if not path.is_file():
            errors.append('Missing upstream runtime file: ' + name)
            continue
        raw = path.read_bytes()
        actual = digest(raw, name)
        inventory[name] = actual
        if actual == entry['sha256']:
            unchanged.append(name)
        elif name in reviewed and actual == reviewed[name]['sha256'] and reviewed[name]['reason']:
            modified.append(name)
            if entry.get('definitions'):
                missing = set(entry['definitions']) - set(definitions(raw))
                if missing:
                    errors.append(name + ': upstream definitions removed: ' + ', '.join(sorted(missing)))
        else:
            errors.append('Unreviewed runtime difference: ' + name)
    for name in reviewed:
        if name not in baseline['files']:
            errors.append('Reviewed path is not in baseline: ' + name)
    additions = []
    for prefix in ('engine', 'ui', 'vendor'):
        for path in sorted((root / prefix).rglob('*')):
            if not path.is_file() or '__pycache__' in path.parts or path.suffix == '.pyc':
                continue
            name = path.relative_to(root).as_posix()
            if name not in inventory:
                additions.append(name)
                inventory[name] = digest(path.read_bytes(), name)
    if errors:
        raise ValueError('\n'.join(errors))
    return {'schema': 1, 'version': metadata['version'], 'upstreamVersion': baseline['version'],
            'upstreamCommit': baseline['commit'], 'baselineFiles': len(baseline['files']),
            'unchangedFiles': len(unchanged), 'reviewedChanges': len(modified), 'missingFiles': [],
            'removedDefinitions': [], 'modifiedFiles': modified, 'addedFiles': additions,
            'engineModules': engine_modules(root), 'files': inventory,
            'physical_console_tested': False}


def verify_bundle(bundle, executable, report):
    """Check the installed data files and all compiled engine modules in its PYZ."""
    bundle = Path(bundle)
    count = 0
    for name, expected in report['files'].items():
        if name.startswith('vendor/poc/templates/'):
            # Both the source worker and the compiled worker resolve adjacent templates.
            locations = (name, name.removeprefix('vendor/'))
        elif name.startswith(('ui/', 'vendor/', 'engine/workers/')):
            locations = (name,)
        elif name.startswith('engine/') and not name.endswith('.py'):
            # Frozen modules live directly under _MEIPASS. Include adjacent data
            # (e.g. bodysliders.json) as well as nested Xbox broker resources.
            locations = (name.removeprefix('engine/'),)
        else:
            continue
        for relative in locations:
            path = bundle / relative
            assert path.is_file(), 'Missing installed resource: ' + relative
            assert digest(path.read_bytes(), name) == expected, 'Installed resource differs: ' + relative
            count += 1
    from PyInstaller.archive.readers import CArchiveReader
    archive = CArchiveReader(str(executable))
    pyz_name = next(name for name in archive.toc if name.lower().endswith('.pyz'))
    pyz = archive.open_embedded_archive(pyz_name)
    missing = sorted(set(report['engineModules']) - set(pyz.toc))
    assert not missing, 'Missing compiled engine modules: ' + ', '.join(missing)
    return {'resourcesChecked': count, 'engineModulesChecked': len(report['engineModules']),
            'missingModules': [], 'missingResources': []}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'build_out' / 'engine-audit.json')
    args = parser.parse_args()
    report = audit()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: report[k] for k in ('baselineFiles', 'unchangedFiles', 'reviewedChanges', 'missingFiles', 'removedDefinitions')}))
