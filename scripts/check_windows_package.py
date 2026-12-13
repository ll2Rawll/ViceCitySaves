#!/usr/bin/env python3
"""Exercise the actual installer and bundled executable on a Windows build host."""
import argparse
import base64
import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import urllib.error
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check_host(exe, desktop):
    """Check the installed PE, including the identity of the Cargo build used by CI."""
    import pefile

    checksum = hashlib.sha256(exe.read_bytes()).hexdigest()
    if desktop is not None:
        assert hashlib.sha256(desktop.read_bytes()).hexdigest() == checksum, 'Installed host differs from Cargo output'
    with pefile.PE(str(exe), fast_load=True) as pe:
        assert pe.FILE_HEADER.Machine == pefile.MACHINE_TYPE['IMAGE_FILE_MACHINE_AMD64']
        assert pe.OPTIONAL_HEADER.Subsystem == pefile.SUBSYSTEM_TYPE['IMAGE_SUBSYSTEM_WINDOWS_GUI']
        clr = pe.OPTIONAL_HEADER.DATA_DIRECTORY[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_COM_DESCRIPTOR']]
        assert not clr.VirtualAddress and not clr.Size, 'Managed executable installed as the native host'
        pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_RESOURCE'],
                                               pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT'],
                                               pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT']])
        # The private engine's runtime DLLs live under app/. The window host
        # must run even on machines without the Visual C++ redistributable.
        entries = pe.DIRECTORY_ENTRY_IMPORT + getattr(pe, 'DIRECTORY_ENTRY_DELAY_IMPORT', [])
        imports = {entry.dll.lower() for entry in entries}
        unexpected = {dll for dll in imports if dll.startswith((b'python', b'vcruntime', b'msvcp14'))
                      or dll in (b'mscoree.dll', b'webview2loader.dll')}
        assert not unexpected, f'Unexpected desktop DLL dependencies: {unexpected}'
        descriptions = {table.entries.get(b'FileDescription') for info in pe.FileInfo for item in info
                        for table in getattr(item, 'StringTable', [])}
        assert b'ViceCitySaves (Rust desktop)' in descriptions, 'Unexpected desktop version resource'
    return {'executable': exe.name, 'sha256': checksum, 'bytes': exe.stat().st_size,
            'cargoOutputVerified': desktop is not None}


def check_legacy_upgrade(setup, bundle, engine):
    """Simulate the previous install layout in the disposable test directory."""
    engine.unlink()
    metadata = bundle / 'VICECITYSAVES.json'
    current = metadata.read_bytes()
    metadata.write_text(json.dumps({**json.loads(current), 'version': '1.1.1'}), encoding='utf-8')
    stale = [bundle / name for name in (
        'webview/lib/Microsoft.Web.WebView2.Core.dll', 'pythonnet/runtime/Python.Runtime.dll',
        'clr_loader/ffi/dlls/amd64/ClrLoader.dll', 'pywebview-6.2.1.dist-info/METADATA')]
    unrelated = bundle / 'webview/keep.txt'
    for path in [*stale, unrelated]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b'upgrade probe')
    setup()
    assert engine.is_file() and metadata.read_bytes() == current
    assert not any(path.exists() for path in stale), 'Old desktop files survived upgrade'
    assert unrelated.read_bytes() == b'upgrade probe', 'Upgrade removed an unrelated file'
    unrelated.unlink()


def check_coast(request, audit):
    """Fetch the design through the installed service as well as checking disk files."""
    from audit_ui_controls import COAST
    data, headers = request('/', with_headers=True)
    html = data.decode('utf-8')
    assert 'data-design="coast"' in html
    # The local Three.js import map remains the only authorized inline script.
    import_map, = re.findall(rb'<script type="importmap">(.*?)</script>', data, re.S)
    digest = base64.b64encode(hashlib.sha256(import_map).digest()).decode('ascii')
    csp = headers['Content-Security-Policy']
    script_src = next(p for p in csp.split(';') if p.strip().startswith('script-src '))
    assert set(script_src.split()) == {'script-src', "'self'", f"'sha256-{digest}'"}, csp
    paths = sorted(name[3:] for name in audit['files'] if name.startswith('ui/coast/'))
    assert COAST <= set(paths), 'Missing design resources in the installed audit'
    types = {'.css': 'text/css', '.js': 'text/javascript', '.webp': 'image/webp', '.svg': 'image/svg+xml'}
    for path in paths:
        if path.endswith(('.js', '.css')):
            assert f'"{path}?v=' in html, 'Missing or unversioned resource: ' + path
        body, headers = request('/' + path, with_headers=True)
        if Path(path).suffix in types:
            assert headers.get_content_type() == types[Path(path).suffix], 'Wrong MIME type: ' + path
        assert headers['X-Content-Type-Options'] == 'nosniff', path
        assert hashlib.sha256(body).hexdigest() == audit['files']['ui/' + path], 'Wrong served bytes: ' + path
    return f'Installed editor serves {len(paths)} Coast resources with verified types, bytes and script policy'


def check_garage_features(request):
    """Exercise the installed engine through HTTP using only synthetic vehicles."""
    sys.path[:0] = [str(ROOT / name) for name in ('engine', 'tests', 'tools')]
    from check_vicecity_vehicles import fixture
    from test_vehicle_fuel import block, with_raw
    from test_vicecity_vehicles import free_spot, raw_record, BANSHEE
    from test_vehicle_underglow import assert_glow
    import garage as g
    import garagearmed
    import vehiclefuel

    state = json.loads(request('/api/state'))
    request('/api/local-close', json.dumps({'selectionId': state['selectionId']}).encode())
    sample = fixture()
    first = g.read(sample)['vehicles'][0]
    sample = with_raw(sample, block(raw_record(sample, first['key']), .25, 64))
    prop = next(p['id'] for p in g.read(sample)['properties'] if p['kind'] == 'garage' and not p['owned'])
    sample, _ = g.apply(sample, {'properties': {'give': [prop]}})
    sample, _ = g.apply(sample, {'add': [{'model': '2ef89e46', 'spot': free_spot(sample)}]})
    bike = next(c for c in g.read(sample)['vehicles'] if c['model'] == '2ef89e46')
    opened = json.loads(request('/api/local-open?name=SARC0001', sample, 'application/octet-stream'))
    assert request('/api/local-file?selectionId=' + opened['selectionId']) == sample
    edit = {'experimental': True, 'refuelAll': True,
            'underglow': [{'key': bike['key'], 'purple': True}],
            'add': [{'model': '2189d250', 'spot': free_spot(sample), 'slotModel': BANSHEE,
                     'armed': True, 'purpleUnderglow': True}]}
    request('/api/patch', json.dumps({'slot': opened['slots'][0]['file'],
                                    'selectionId': opened['selectionId'], 'garage': edit}).encode())
    deadline = time.monotonic() + 60
    while True:
        state = json.loads(request('/api/state'))
        if state['job']['status'] != 'running':
            break
        if time.monotonic() > deadline:
            raise TimeoutError('Packaged garage edit did not finish.')
        time.sleep(.2)
    assert state['job']['status'] == 'done', state['job']
    result = request('/api/local-file?selectionId=' + opened['selectionId'])
    garage = g.read(result)
    assert garage['fuel'] == {'ready': 0, 'full': 3, 'skipped': 0}
    old, new = raw_record(sample, first['key']), raw_record(result, first['key'])
    off = vehiclefuel.inspect(old)[0]
    assert new == old[:off] + vehiclefuel.FULL + old[off + 4:]
    for model in ('2ef89e46', '2189d250'):
        assert_glow(result, next(c for c in garage['vehicles'] if c['model'] == model))
    apc = next(c for c in garage['vehicles'] if c['model'] == '2189d250')
    assert apc['slotModel'] == 'Banshee'
    assert set(garagearmed.ARMED[0x2189d250]['weapons']) <= set(g.record_words(raw_record(result, apc['key'])))
    app_js = request('/app.js')
    assert b'Fill all gas tanks' in app_js and b'Purple underglow' in app_js
    request('/api/local-close', json.dumps({'selectionId': opened['selectionId']}).encode())
    return ['Installed app refills existing and new vehicle fuel to 100%; other fuel-block bytes preserved',
            'Installed app applies purple underglow to an existing motorcycle and new Armed APC; alias and weapons preserved',
            'Bundled UI includes Fill all gas tanks and Purple underglow controls']


def check_custom_ammo(request):
    """Roundtrip custom counts through the installed executable, not the source engine."""
    from test_custom_ammo import fixture, change, assert_only_counts, rows

    sample = fixture()
    opened = json.loads(request('/api/local-open?name=SARC0001', sample, 'application/octet-stream'))
    edits = [change(sample, inv=0, count=4321, custom=True), change(sample, inv=1, count=9999, custom=True)]
    request('/api/patch', json.dumps({'slot': opened['slots'][0]['file'],
                                    'selectionId': opened['selectionId'], 'ammo': edits}).encode())
    deadline = time.monotonic() + 60
    while True:
        state = json.loads(request('/api/state'))
        if state['job']['status'] != 'running':
            break
        if time.monotonic() > deadline:
            raise TimeoutError('Packaged custom ammo edit did not finish.')
        time.sleep(.2)
    assert state['job']['status'] == 'done', state['job']
    result = request('/api/local-file?selectionId=' + opened['selectionId'])
    assert_only_counts(sample, result, edits)
    assert [a['value'] for a in rows(result) if a['type'] == 'pistol'] == [4321, 9999]
    assert b'data-ammo-custom' in request('/app.js')
    request('/api/local-close', json.dumps({'selectionId': opened['selectionId']}).encode())
    reopened = json.loads(request('/api/local-open?name=SARC0001', result, 'application/octet-stream'))
    assert request('/api/local-file?selectionId=' + reopened['selectionId']) == result
    request('/api/local-close', json.dumps({'selectionId': reopened['selectionId']}).encode())
    return ['Installed app writes and reopens custom ammo counts of 4,321 for Lucia and 9,999 for Jason; unrelated save values preserved',
            'Bundled UI includes the Custom amount controls; no in-game cap bypass claimed']


def check(installer, desktop=None):
    if sys.platform != 'win32':
        raise SystemExit('This check must run on Windows against the real setup executable.')
    metadata = json.loads((ROOT / 'VICECITYSAVES.json').read_text(encoding='utf-8'))
    version = metadata['version']
    installer = installer.resolve()
    report = {'version': version, 'upstreamVersion': metadata['upstreamVersion'], 'commit': os.environ.get('GITHUB_SHA'), 'platform': 'Windows',
              'checks': [], 'physical_console_tested': False}
    with tempfile.TemporaryDirectory(prefix='ViceCitySaves release ') as temporary:
        # Expand the short names Windows can use for TEMP before comparing
        # installed executable paths with the process image names.
        base = Path(temporary).resolve()
        install = base / 'Installed app é'
        user = base / 'User data é'
        data = user / 'ViceCitySaves'
        data.mkdir(parents=True)
        marker = data / 'backup-preservation-check.txt'
        marker.write_text('Keep user data during upgrades and uninstall.', encoding='utf-8')
        (data / 'config.json').write_text('{"autoUpdate": false}', encoding='utf-8')
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('PYTHON', 'SAVEGARAGE_', 'WEBVIEW2_'))}
        env.update(LOCALAPPDATA=str(user), SAVEGARAGE_NO_BROWSER='1',
                   PATH=str(Path(os.environ['SystemRoot']) / 'System32'))
        process = None

        def setup():
            subprocess.run([str(installer), '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART',
                            '/SP-', '/DIR=' + str(install), '/LOG=' + str(base / 'install.log')],
                           env=env, check=True, timeout=180)

        try:
            setup()
            exe = install / 'ViceCitySaves.exe'
            engine = install / 'ViceCityEngine.exe'
            assert exe.is_file() and engine.is_file()
            report['desktop'] = check_host(exe, desktop)
            bundle = install / 'app'
            for obsolete in ('webview', 'pythonnet', 'clr_loader'):
                assert not (bundle / obsolete).exists(), 'Obsolete desktop dependency: ' + obsolete
            report['checks'].append('Native x64 Rust GUI and separate engine installed without the previous managed shell')
            from audit_upstream_engine import audit, verify_bundle
            engine_audit = audit()
            bundled_audit = json.loads((bundle / 'engine-audit.json').read_text('utf-8'))
            assert bundled_audit == engine_audit, 'Installed audit does not match this source build'
            report['engineAudit'] = verify_bundle(bundle, engine, engine_audit)
            report['engineAudit'].update(upstreamCommit=engine_audit['upstreamCommit'],
                                       baselineFiles=engine_audit['baselineFiles'],
                                       reviewedChanges=engine_audit['reviewedChanges'])
            report['checks'].append('Every upstream runtime file accounted for; all engine modules and runtime assets present in installed package')
            for path in ['VICECITYSAVES.json', 'LICENSE', 'NOTICE', 'CREDITS.md', 'ui/index.html',
                         'ui/app.js', 'vendor', 'engine/workers', 'licenses/desktop/THIRD-PARTY-NOTICES.txt',
                         'licenses/desktop/rust/COPYRIGHT-library.html', 'licenses/desktop/rust/licenses',
                         'xbox_cloud/windows/native_storage_broker.ps1']:
                assert (bundle / path).exists(), path
            assert not list(install.rglob('relay.token')), 'Official upstream credentials must not ship.'
            report['checks'].append('Silent per-user installation; bundled UI, workers, fork marker and notices')
            worker = subprocess.run([str(exe), '--mod', 'poc.dt_download', '--help'],
                                    cwd=base, env=env, check=True, capture_output=True,
                                    text=True, encoding='utf-8', timeout=30)
            assert 'usage:' in worker.stdout and '--entry-id' in worker.stdout
            report['checks'].append('Packaged transfer worker loads through --mod without external Python')
            # Build only local metadata, without an account, connection, or console.
            sample_image = base / 'SARC0003'
            sample_image.write_bytes(b'Synthetic transfer smoke test')
            db, manifest = base / 'metadata.db', base / 'manifest.json'
            subprocess.run([str(exe), '--mod', 'poc.dt_metadata', '--output', str(db),
                            '--user-id', '00000001', '--title-id', 'PPSA00001', '--assets', str(base / 'assets'),
                            '--external-image', str(sample_image), '--manifest-output', str(manifest)],
                           cwd=base, env=env, check=True, capture_output=True, timeout=30)
            assert db.read_bytes().startswith(b'SQLite format 3\0')
            row, = json.loads(manifest.read_text('utf-8'))['65536']['files']
            assert row['file'] == sample_image.name and row['size'] == sample_image.stat().st_size
            report['checks'].append('Packaged metadata worker creates a local transfer database and manifest from its template')
            with socket.socket() as sock:
                sock.bind(('127.0.0.1', 0))
                port = sock.getsockname()[1]
            url = f'http://127.0.0.1:{port}'
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

            def request(path, body=None, content_type='application/json', *, with_headers=False):
                req = urllib.request.Request(url + path, data=body,
                                             headers={'Content-Type': content_type, 'Origin': url})
                try:
                    with opener.open(req, timeout=20) as response:
                        data = response.read()
                        return (data, response.headers) if with_headers else data
                except urllib.error.HTTPError as error:
                    raise AssertionError(f'{path}: HTTP {error.code}: {error.read().decode("utf-8", "replace")}') from error

            process = subprocess.Popen([str(exe), '--no-browser', '--port', str(port)], cwd=base, env=env)
            deadline = time.monotonic() + 60
            while True:
                assert process.poll() is None, 'Packaged app exited before serving the editor.'
                try:
                    state = json.loads(request('/api/state'))
                    break
                except OSError:
                    if time.monotonic() > deadline:
                        raise TimeoutError('Packaged editor did not become ready.')
                    time.sleep(0.5)
            assert state['application'] == 'ViceCitySaves' and state['appVersion'] == version
            assert state['version'] == metadata['upstreamVersion']
            assert not state.get('uiMissing'), state['uiMissing']
            report['checks'].append(check_coast(request, engine_audit))
            assert b'data-st-owned-q' in request('/app.js') and b'.vc-car-finder' in request('/modshop.css')
            app_script = request('/app.js')
            assert b'window.SGXboxFlow.saveBarAction(' in app_script
            assert b'window.SGXboxFlow.editorSend(' not in app_script
            assert b'function saveBarAction(' in request('/xbox-download.js')
            report['checks'].append('Installed Xbox UI puts Send to Xbox in the saved-edits bubble and removes the page-bottom duplicate')
            assert state['canQuit'] and state['update']['mode'] != 'install'
            assert b'ViceCitySaves' in request('/')
            assert len(request('/app.js')) > 10000
            report['checks'].append('Bundled executable starts without Python on PATH; editor and assets served')
            report['checks'].append('Updated upstream engine version and compact Mod shop assets verified in the installed app')
            subprocess.run([str(exe), '--no-browser', '--port', str(port)], cwd=base,
                           env=env, check=True, timeout=30)
            assert process.poll() is None
            report['checks'].append('Second launch reuses the running ViceCitySaves service')
            sys.path.insert(0, str(ROOT / 'tests'))
            from test_platforms import money_jsav
            import money
            sample = money_jsav()
            opened = json.loads(request('/api/local-open?name=SARC0003', sample, 'application/octet-stream'))
            assert opened['localEdit'] and opened['slots'], opened
            assert request('/api/local-file?selectionId=' + opened['selectionId']) == sample
            report['checks'].append('Synthetic save import and byte-identical export through the installed app')
            # A missing or misplaced JSON file silently disables sliders in a frozen charlooks module.
            slot_query = urllib.parse.urlencode({'file': opened['slots'][0]['file']})
            items = json.loads(request('/api/items?' + slot_query))
            sliders = json.loads((ROOT / 'engine' / 'bodysliders.json').read_text('utf-8'))['sliders']
            assert sliders and items['charLooks']['sliders'] == sliders, 'Incomplete installed body sliders'
            report['checks'].append(f'Installed editor exposes all {len(sliders)} body sliders with their original options')
            cash = next(item for item in money.scan(sample)['items'] if item['kind'] == 'cash')
            change = {'inv': cash['inv'], 'idx': cash['idx'], 'kind': 'cash',
                      'value': cash['value'], 'newValue': cash['value'] + 1}
            body = {'slot': opened['slots'][0]['file'], 'selectionId': opened['selectionId'], 'money': [change]}
            request('/api/patch', json.dumps(body).encode())
            deadline = time.monotonic() + 30
            while True:
                state = json.loads(request('/api/state'))
                if state['job']['status'] != 'running':
                    break
                if time.monotonic() > deadline:
                    raise TimeoutError('Saving the synthetic edit did not finish.')
                time.sleep(0.2)
            assert state['job']['status'] == 'done', state['job']
            edited = request('/api/local-file?selectionId=' + opened['selectionId'])
            assert next(item for item in money.scan(edited)['items'] if item['kind'] == 'cash')['value'] == cash['value'] + 1
            report['checks'].append('Synthetic cash edit is saved and verified in exported bytes')
            report['checks'].extend(check_garage_features(request))
            report['checks'].extend(check_custom_ammo(request))
            request('/api/quit', b'{}')
            assert process.wait(timeout=20) == 0
            process = None
            from check_windows_desktop import check_desktop
            checks, metrics = check_desktop(exe, base, env, version)
            report['checks'].extend(checks)
            report['desktop'].update(metrics)
            settings = data / 'settings.json'
            saved = settings.read_bytes()
            preferences = json.loads(saved)
            assert preferences['format'] == 'ViceCitySaves/appearance/1'
            assert preferences['settings']['vicecitysaves:waterfront'] == 'daybreak'
            assert 'save-garage-platform' not in preferences['settings']
            setup()
            assert exe.is_file() and engine.is_file() and marker.read_text(encoding='utf-8').startswith('Keep user data')
            assert settings.read_bytes() == saved
            report['checks'].append('Reinstallation preserves existing user data')
            check_legacy_upgrade(setup, bundle, engine)
            assert check_host(exe, desktop)['sha256'] == report['desktop']['sha256']
            assert marker.read_text(encoding='utf-8').startswith('Keep user data')
            assert settings.read_bytes() == saved
            report['checks'].append('Simulated 1.1.1 upgrade removes old desktop libraries and keeps unrelated files')
            subprocess.run([str(install / 'unins000.exe'), '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART'],
                           env=env, check=True, timeout=120)
            assert not exe.exists() and not engine.exists()
            assert marker.exists() and (data / 'config.json').exists()
            assert settings.read_bytes() == saved
            report['checks'].append('Uninstall removes the app and preserves user files and settings')
        finally:
            if process is not None and process.poll() is None:
                process.kill()
                process.wait(timeout=20)
            if (base / 'install.log').exists():
                (ROOT / 'build_out' / 'installer-test.log').write_bytes((base / 'install.log').read_bytes())
            if (data / 'logs' / 'startup.log').exists():
                (ROOT / 'build_out' / 'startup-test.log').write_bytes((data / 'logs' / 'startup.log').read_bytes())
    output = ROOT / 'build_out' / 'release' / 'windows-validation.json'
    (output.parent / 'engine-audit.json').write_text(json.dumps(engine_audit, indent=2) + '\n', encoding='utf-8')
    output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--installer', required=True, type=Path)
    parser.add_argument('--desktop', type=Path, help='Cargo-built host to compare against the installed executable')
    args = parser.parse_args()
    check(args.installer, args.desktop)
