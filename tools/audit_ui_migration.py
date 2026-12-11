"""Repeatable source inventory for the Rust UI migration (no save/account access).

This is a discovery index, not a feature-parity test. JavaScript entries are
lexical candidates, with source lines; computed actions need manual review.
Python constants are obtained from the AST, without importing the service.
"""
import argparse
import ast
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/rust-ui/source-inventory.json'


def candidates(text, pattern):
    return [{'value': m.group(1), 'line': text.count('\n', 0, m.start()) + 1}
            for m in re.finditer(pattern, text)]


def inventory():
    files = {}
    for path in sorted((ROOT / 'ui').glob('*')):
        if path.suffix not in ('.js', '.css', '.html'):
            continue
        raw = path.read_bytes()
        text = raw.decode('utf-8')
        row = {'bytes': len(raw), 'lines': len(text.splitlines()),
               'sha256': hashlib.sha256(raw).hexdigest()}
        if path.suffix == '.js':
            row.update({
                'functions': candidates(text, r'\bfunction\s+([A-Za-z_$][\w$]*)\s*\('),
                'api_references': candidates(text, r'[\x27\x22\x60](/api/[^\x27\x22\x60\s]*)'),
                'action_attributes': candidates(text, r'data-(?:act|xbox-action)="([^"]+)"'),
                'data_attributes': sorted(set(re.findall(r'\b(data-[a-z][\w-]*)', text))),
                'storage_key_candidates': candidates(text, r'[\x27\x22](save-garage-[^\x27\x22]+)[\x27\x22]'),
            })
        files[str(path.relative_to(ROOT))] = row

    backend = {}
    for path in sorted((ROOT / 'engine').rglob('*.py')):
        text = path.read_text()
        tree = ast.parse(text)
        api = [{'value': n.value, 'line': n.lineno}
               for n in ast.walk(tree) if isinstance(n, ast.Constant)
               and isinstance(n.value, str) and n.value.startswith('/api/')
               and '\n' not in n.value]
        if api:
            backend[str(path.relative_to(ROOT))] = sorted(api, key=lambda r: r['line'])

    app = ast.parse((ROOT / 'engine/app.py').read_text())
    patch = next(n for n in app.body if isinstance(n, ast.FunctionDef) and n.name == 'patch_edits')
    patch_keys = sorted({n.args[0].value for n in ast.walk(patch)
                        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                        and isinstance(n.func.value, ast.Name) and n.func.value.id == 'body'
                        and n.func.attr == 'get' and n.args and isinstance(n.args[0], ast.Constant)})
    tests = []
    for path in sorted((ROOT / 'tests').glob('test_*.py')):
        tree = ast.parse(path.read_text())
        tests.append({'file': str(path.relative_to(ROOT)), 'test_definitions': sum(
            isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith('test_')
            for n in ast.walk(tree))})
    return {
        'schema': 'vicecitysaves-ui-inventory/1',
        'baseline_commit': 'd847c4a6a6897926e743da660c0d158d6bc00a12',
        'method': 'Python AST; JavaScript lexical candidates, not an AST or exhaustive behavior proof',
        'ui_files': files, 'backend_api_literals': backend,
        'patch_body_keys_including_aliases': patch_keys,
        'translation_files': [p.name for p in sorted((ROOT / 'ui/i18n').glob('*.json'))],
        'test_modules': tests,
        'browser_checks': [str(p.relative_to(ROOT)) for p in sorted((ROOT / 'tools').glob('check_*.py'))],
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='compare the recorded inventory without writing')
    args = parser.parse_args()
    result = inventory()
    rendered = json.dumps(result, indent=2, ensure_ascii=False) + '\n'
    if args.check:
        if not OUT.exists() or OUT.read_text() != rendered:
            raise SystemExit('Source inventory differs. Review the baseline before regenerating it.')
    else:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(rendered)
    print(json.dumps({
        'output': str(OUT.relative_to(ROOT)),
        'ui_files': len(result['ui_files']),
        'function_candidates': sum(len(v.get('functions', [])) for v in result['ui_files'].values()),
        'distinct_client_api_references': len({r['value'] for v in result['ui_files'].values() for r in v.get('api_references', [])}),
        'patch_keys': result['patch_body_keys_including_aliases'],
        'test_modules': len(result['test_modules']),
        'test_definitions': sum(v['test_definitions'] for v in result['test_modules']),
    }, indent=2))
