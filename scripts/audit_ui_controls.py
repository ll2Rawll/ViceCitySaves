#!/usr/bin/env python3
"""Compare the editor's controls with the pre-Coast release without needing a Git checkout.

The baseline is inventory(ui_sources(ui)) from the archived source commit.
Matching names and destinations lets labels, styles and DOM order evolve.
The installed-window smoke test exercises navigation, edits and export.
"""
import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / 'packaging' / 'ui-controls.json'
STYLES = ('base', 'shell', 'editor', 'wardrobe', 'tools', 'garage', 'transfers', 'moment', 'motion')
SCRIPTS = ('coast', 'skyline', 'editor', 'garage', 'wardrobe', 'tools', 'transfers', 'moment')
SCENES = ('bay', 'midnight', 'daybreak')
COAST = ({f'coast/{name}.css' for name in STYLES} | {f'coast/{name}.js' for name in SCRIPTS}
         | {f'coast/{name}.webp' for name in SCENES} | {'coast/mark.svg'})


def baseline():
    return json.loads(BASELINE.read_text('utf-8'))


def ui_sources(ui):
    """The app's own templates and controllers, including lazy-loaded modules."""
    paths = [ui / 'index.html'] + sorted(p for p in ui.rglob('*.js') if 'vendor' not in p.relative_to(ui).parts)
    return {p.relative_to(ui).as_posix(): p.read_text('utf-8') for p in paths}


def table(source, name):
    # These navigation declarations contain only arrays of quoted strings.
    match = re.search(r'\bconst\s+' + name + r'\s*=\s*(\[.*?\])\s*;', source, re.S)
    if not match:
        raise ValueError('Missing navigation table: ' + name)
    return ast.literal_eval(match[1])


def dispatch_names(text):
    key = r'(?<!typeof )(?:\b(?:a|act|action)|\bdataset\.act)'
    names = set(re.findall(key + r'''\s*===\s*['"]([\w-]+)['"]''', text))
    for group in re.findall(r'\[([^\[\]]+)\]\.includes\((?:b\.)?' + key + r'\)', text):
        names.update(re.findall(r'''['"]([\w-]+)['"]''', group))
    return sorted(names)


def inventory(sources):
    app, xbox = sources['app.js'], sources['xbox-download.js']
    html = sources['index.html']
    text = '\n'.join(sources.values())
    # Ignore CSS selectors like [data-act="save"] when looking for a button.
    actions = re.findall(r'''(?<!\[)\bdata-act=["']([\w-]+)["']''', text)
    templates = re.findall(r'(?<!\[)\bdata-act="([^"]*\$\{[^"]*)"', text)
    # A shared template may emit many distinct buttons, such as the consumable
    # controls and the per-problem action offered by a repair card.
    generated = re.findall(r"""\b(?:(?:btn|tgl|back|spBox|cam|tool)\(|(?<!-)act\s*[:=])\s*['"]([\w-]+)['"]""", app)
    # Direct dispatch, action groups, and NPC aliases are independent of markup.
    aliases = re.findall(r"""['"](ns-[\w-]+)['"]\s*:\s*['"](cl-[\w-]+)['"]""", app)
    hooks = re.findall(r'(?<!\[)\bdata-([a-zA-Z0-9-]+)(?<!-)(?=[=\s>])', text)
    # Auxiliary editors, Xbox and form inputs have independent event handlers.
    fields = re.findall(r'''(?<!\[)\bdata-(?!act=)([\w-]+)=["']([a-zA-Z][\w-]*)["']''', text)
    # The numeric controls come from a shared generator.
    fields += [('edit', kind) for kind in re.findall(r"""\bcell\(\{\s*kind:\s*['"]([\w-]+)['"]""", app)]
    # The list used to style buttons contains some of the same words as the
    # dispatcher. Losing the actual Send to Xbox branch must still fail.
    perform = xbox.partition('async function perform(')[2].partition('\n  }')[0]
    return {
        'playstationSteps': [row[0] for row in table(app, 'STEPS')],
        'xboxSteps': [row[0] for row in table(xbox, 'steps')],
        'sections': [row[0] for row in table(app, 'SECTIONS')],
        'tasks': [':'.join((row[0], row[4], row[5])) for row in table(app, 'TASKS')],
        'moreTools': table(app, 'MORE_TOOLS'),
        'shellIds': sorted(set(re.findall(r'\bid="(?!i-)([\w-]+)"', html))),
        'actions': sorted(set(actions)),
        'actionTemplates': sorted({' '.join(s.split()) for s in templates}),
        'generatedActions': sorted(set(generated)),
        'dispatch': dispatch_names(text),
        'aliases': sorted(':'.join(pair) for pair in aliases),
        'dispatchPrefixes': sorted(set(re.findall(r"""\ba\.startsWith\(['"]([\w-]+)['"]\)""", app))),
        'xboxButtons': sorted(set(re.findall(r"""\bbutton\(['"]([\w-]+)['"]""", xbox))),
        'xboxDispatch': dispatch_names(perform),
        'fields': sorted({':'.join(pair) for pair in fields}),
        'dataAttributes': sorted(set(hooks)),
        'datasetAccess': sorted(set(re.findall(r'\bdataset\??\.([a-zA-Z0-9_]+)', text))),
        'events': sorted(set(re.findall(r"""\.addEventListener\(\s*['"]([\w:-]+)['"]""", text))),
        'apiPaths': sorted(set(re.findall(r'/api/[a-zA-Z0-9_/-]+', text))),
    }


def compare(expected, current):
    """Permit additions. Missing entries must be reviewed explicitly."""
    missing = []
    for key, entries in expected.items():
        lost = set(entries) - set(current.get(key, []))
        if lost:
            missing.append(f'{key}: ' + ', '.join(sorted(lost)))
    if missing:
        raise ValueError('Missing UI controls or handlers:\n' + '\n'.join(missing))


def check_assets(ui):
    html = re.sub(r'<!--.*?-->', '', (ui / 'index.html').read_text('utf-8'), flags=re.S)
    if not re.search(r'<html\b[^>]*\bdata-design="coast"', html):
        raise ValueError('Missing Coast design marker')
    # Double-quoted relative URLs also enable pagecheck and server cache versioning.
    styles = re.findall(r'<link\b[^>]*?\shref="(coast/[^"?#]+\.css)"', html)
    scripts = re.findall(r'(<script\b[^>]*?\ssrc="(coast/[^"?#]+\.js)"[^>]*>)', html)
    linked = styles + [name for tag, name in scripts]
    for name in sorted(COAST):
        path = ui / name
        if not path.is_file() or not path.stat().st_size:
            raise ValueError('Missing or empty Coast resource: ' + name)
        if path.suffix == '.webp':
            with path.open('rb') as stream:
                header = stream.read(12)
            if header[:4] != b'RIFF' or header[8:12] != b'WEBP':
                raise ValueError('Invalid Coast WebP: ' + name)
        if path.suffix in ('.css', '.js'):
            if linked.count(name) != 1:
                raise ValueError('Expected one local reference to ' + name)
            source = path.read_text('utf-8')
            if not re.sub(r'/\*.*?\*/', '', source, flags=re.S).strip():
                raise ValueError('Placeholder Coast resource: ' + name)
            if path.suffix == '.js' and re.search(r'''<[^>]+\son[a-z]+=["']''', source):
                raise ValueError('Inline event handler blocked by the editor policy: ' + name)
    if styles[0] != 'coast/base.css' or styles[-1] != 'coast/motion.css':
        raise ValueError('Load Coast base styles first and motion styles last')
    # The feature scripts register handlers with window.CoastFX as soon as they run.
    if scripts[0][1] != 'coast/coast.js':
        raise ValueError('Load coast/coast.js before the Coast feature scripts')
    for tag, name in scripts:
        if not re.search(r'\sdefer\b', tag) or re.search(r'\sasync\b', tag):
            raise ValueError('Load Coast scripts in order with defer: ' + name)


def audit(ui=ROOT / 'ui'):
    original = baseline()
    current = inventory(ui_sources(ui))
    compare(original['controls'], current)
    check_assets(ui)
    return {key: len(values) for key, values in original['controls'].items()}


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
