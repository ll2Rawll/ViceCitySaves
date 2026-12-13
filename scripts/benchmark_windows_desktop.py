"""Compare installed Windows desktops on a disposable GitHub-hosted runner."""
import argparse
import ctypes
import hashlib
import json
import os
import platform
import socket
import statistics
import subprocess
import sys
import tempfile
import time
from ctypes import wintypes
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'build_out' / 'desktop-comparison.json'
# ViceCitySaves-1.1.1-windows-x64-setup.exe, from the v1.1.1 release SHA256SUMS.txt.
PREVIOUS_SHA256 = '1598c562d7f86fdeb103d0caf7b030d59d09bad1a5eae3093dfb68a3db5b5a39'
SILENT = ['/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART']


def sha256(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def require_clean_runner():
    # Even with /DIR and LOCALAPPDATA overridden, Inno writes shortcuts and HKCU.
    if (sys.platform != 'win32' or not __debug__ or os.getenv('GITHUB_ACTIONS') != 'true'
            or os.getenv('RUNNER_ENVIRONMENT') != 'github-hosted'):
        raise SystemExit('Run only on a disposable GitHub-hosted Windows runner, without Python -O.')
    import winreg
    key = r'Software\Microsoft\Windows\CurrentVersion\Uninstall\{C9D4CBE3-1CC5-4EC1-8BBE-5CD78CFC59B6}_is1'
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for view in (winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY):
            try:
                with winreg.OpenKey(hive, key, 0, winreg.KEY_READ | view):
                    raise SystemExit('An existing ViceCitySaves installation was found.')
            except FileNotFoundError:
                pass


def profile(folder):
    local, roaming, temp = folder / 'Local', folder / 'Roaming', folder / 'Temp'
    data = local / 'ViceCitySaves'
    for path in (data, roaming, temp):
        path.mkdir(parents=True)
    (data / 'config.json').write_text('{"autoUpdate":false}', encoding='utf-8')
    env = {k: v for k, v in os.environ.items() if k.upper() in {
        'WINDIR', 'SYSTEMROOT', 'SYSTEMDRIVE', 'COMSPEC', 'PATHEXT', 'OS', 'USERNAME',
        'USERDOMAIN', 'COMPUTERNAME', 'NUMBER_OF_PROCESSORS', 'PROCESSOR_ARCHITECTURE',
        'PROGRAMDATA', 'ALLUSERSPROFILE', 'PROGRAMFILES', 'PROGRAMFILES(X86)', 'PROGRAMW6432',
        'COMMONPROGRAMFILES', 'COMMONPROGRAMFILES(X86)', 'COMMONPROGRAMW6432', 'PUBLIC',
    }}
    env.update(USERPROFILE=str(folder), LOCALAPPDATA=str(local), APPDATA=str(roaming),
               TEMP=str(temp), TMP=str(temp), PATH=str(Path(os.environ['SystemRoot']) / 'System32'))
    return env, data


def visible_window(pid):
    user = ctypes.WinDLL('user32', use_last_error=True)
    user.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    user.FindWindowW.restype = wintypes.HWND
    user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user.IsWindowVisible.argtypes = [wintypes.HWND]
    user.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        hwnd = user.FindWindowW(None, 'ViceCitySaves')
        owner = wintypes.DWORD()
        if (hwnd and user.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
                and owner.value == pid and user.IsWindowVisible(hwnd)):
            return user, hwnd
        time.sleep(0.01)
    raise TimeoutError('The tested desktop did not show its own native window.')


def memory_snapshot(host, children, engine_name):
    import psutil

    rows = []
    for process in [host, *sorted(children, key=lambda child: child.pid)]:
        try:
            name = process.name().lower()
            if process == host:
                role = 'host'
            elif name == engine_name.lower() and '--no-browser' in process.cmdline():
                role = 'engine'
            elif name == 'msedgewebview2.exe':
                role = 'webview'
            else:
                role = 'other'
            info = process.memory_info()
        except psutil.NoSuchProcess:
            continue
        rows.append({'role': role, 'name': name, 'privateBytes': info.private, 'workingSetBytes': info.rss})
    roles = [row['role'] for row in rows]
    assert roles.count('host') == roles.count('engine') == 1 and 'webview' in roles, roles
    return rows


def launch(exe, env, data, version):
    import psutil
    from check_windows_desktop import connect_webview
    from playwright.sync_api import sync_playwright

    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    env = dict(env, WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=f'--remote-debugging-port={port}')
    engine_name = exe.name if version == '1.1.1' else 'ViceCityEngine.exe'
    with sync_playwright() as playwright:
        children = set()
        started = time.perf_counter()
        process = subprocess.Popen([str(exe)], cwd=data.parent, env=env)
        try:
            page = connect_webview(playwright, process, port)
            user, hwnd = visible_window(process.pid)
            ready_ms = round((time.perf_counter() - started) * 1000, 2)
            time.sleep(1)
            host = psutil.Process(process.pid)
            children.update(host.children(recursive=True))
            rows = memory_snapshot(host, children, engine_name)
            timing = page.evaluate("""() => {
                const nav = performance.getEntriesByType('navigation')[0];
                return {
                    responseStartMs: nav.responseStart,
                    domContentLoadedMs: nav.domContentLoadedEventEnd,
                    loadMs: nav.loadEventEnd,
                    firstContentfulPaintMs: performance.getEntriesByName('first-contentful-paint')[0]?.startTime ?? null
                };
            }""")
            state = page.evaluate("""async () => {
                const {application, appVersion, shell, dataFolder} = await (await fetch('/api/state')).json();
                return {application, appVersion, shell, dataFolder};
            }""")
            assert state['application'] == 'ViceCitySaves' and state['appVersion'] == version
            assert state['shell'] == 'windows/1.0' and Path(state['dataFolder']).samefile(data)
            browser = page.context.browser
            runtime = browser.version if browser else page.evaluate('navigator.userAgent')
            closing = time.perf_counter()
            assert user.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE
            assert process.wait(timeout=20) == 0
            _, alive = psutil.wait_procs(children, timeout=10)
            assert not alive, 'Normal close left a service or renderer running.'
            close_ms = round((time.perf_counter() - closing) * 1000, 2)
        finally:
            if process.poll() is None:
                try:
                    children.update(psutil.Process(process.pid).children(recursive=True))
                except psutil.NoSuchProcess:
                    pass
                process.kill()
                process.wait(timeout=10)
            for child in children:
                try:
                    if child.is_running():
                        child.kill()
                except psutil.NoSuchProcess:
                    pass
            psutil.wait_procs(children, timeout=10)
    return {'launchToChooserMs': ready_ms, 'closeTreeMs': close_ms, 'webView2Version': runtime,
            **timing, 'hostPrivateBytes': rows[0]['privateBytes'],
            'treePrivateBytes': sum(row['privateBytes'] for row in rows), 'processes': rows}


def measure(exe, env, data, version):
    assert not (data / 'webview').exists(), 'Cold start requires a fresh WebView2 profile.'
    cold = launch(exe, env, data, version)
    warm = [launch(exe, env, data, version) for _ in range(3)]
    median = {key: statistics.median(row[key] for row in warm)
              for key in cold if key.endswith(('Ms', 'Bytes')) and all(row[key] is not None for row in warm)}
    print(f"{version} warm median {json.dumps(median)}", flush=True)
    return {'version': version, 'cold': cold, 'warm': warm, 'warmMedian': median}


def compare(previous, installer):
    if sha256(previous) != PREVIOUS_SHA256:
        raise SystemExit('Previous installer does not match the verified 1.1.1 Windows release.')
    require_clean_runner()
    version = json.loads((ROOT / 'VICECITYSAVES.json').read_text('utf-8'))['version']
    report = {
        'commit': os.getenv('GITHUB_SHA'), 'windows': platform.version(), 'image': os.getenv('ImageVersion'),
        'previousInstallerSha256': PREVIOUS_SHA256, 'installerSha256': sha256(installer),
        'method': {
            'order': '1.1.1 first, then upgrade in place. Each timed series uses its own fresh profile.',
            'cold': 'First launch per profile. Windows and filesystem caches are shared.',
            'warm': 'Three further launches per profile, with a separate median for each metric.',
            'launchToChooserMs': 'Before Popen to visible native window, three visible chooser actions, complete document and loaded fonts. Includes CDP attachment and polling.',
            'navigation': 'WebView2 performance entries in milliseconds since navigation start.',
            'memory': 'Windows private bytes one second after chooser checks. Tree includes host and all live descendants. Working sets per process can include shared pages.',
            'closeTreeMs': 'WM_CLOSE until host exits successfully and observed descendants have exited.',
        },
    }
    with tempfile.TemporaryDirectory(prefix='VCS benchmark ', dir=os.environ['RUNNER_TEMP']) as tmp:
        base = Path(tmp)
        install = base / 'Installed'
        exe = install / 'ViceCitySaves.exe'
        bundle = install / 'app'
        legacy = [bundle / path for path in ('webview/lib/Microsoft.Web.WebView2.WinForms.dll',
                                            'pythonnet/runtime/Python.Runtime.dll', 'pywebview-6.2.1.dist-info/METADATA')]
        old_env, old_data = profile(base / 'Original')
        new_env, new_data = profile(base / 'Fresh')
        for data in (old_data, new_data):
            (data / 'backups').mkdir()
            (data / 'backups' / 'preserve.bin').write_bytes(os.urandom(1024))
        original = (old_data / 'backups' / 'preserve.bin').read_bytes()

        def verify_data():
            assert (old_data / 'backups' / 'preserve.bin').read_bytes() == original, 'Synthetic backup changed.'
            assert json.loads((old_data / 'config.json').read_text('utf-8'))['autoUpdate'] is False

        def setup(path, expected):
            subprocess.run([str(path), *SILENT, '/SP-', '/DIR=' + str(install)],
                           cwd=base, env=old_env, check=True, timeout=180)
            assert exe.is_file() and json.loads((bundle / 'VICECITYSAVES.json').read_text('utf-8'))['version'] == expected
            verify_data()

        uninstaller = install / 'unins000.exe'
        try:
            setup(previous, '1.1.1')
            assert all(path.is_file() for path in legacy) and not (install / 'ViceCityEngine.exe').exists()
            report['previous'] = measure(exe, old_env, old_data, '1.1.1')
            verify_data()
            setup(installer, version)
            assert (install / 'ViceCityEngine.exe').is_file() and not any(path.exists() for path in legacy)
            report['current'] = measure(exe, new_env, new_data, version)
            report['upgradeLaunch'] = launch(exe, old_env, old_data, version)
            verify_data()
        finally:
            if uninstaller.is_file():
                # Inno's final helper can hold _unins-done.tmp after the
                # launcher exits. Give that helper the disposable runner's
                # own temp root, outside our short-lived profile directory.
                temp = os.environ['RUNNER_TEMP']
                uninstall_env = dict(old_env, TMP=temp, TEMP=temp)
                subprocess.run([str(uninstaller), *SILENT], env=uninstall_env, cwd=base, check=True, timeout=120)
        assert not exe.exists() and not (install / 'ViceCityEngine.exe').exists()
        verify_data()
        report['upgrade'] = {'legacyHostFilesRemoved': True, 'originalProfileOpened': True,
                             'backupAndSettingsPreservedThroughUninstall': True}

    before, after = (report[key]['warmMedian'] for key in ('previous', 'current'))
    report['warmMedianChangePercent'] = {
        key: round(100 * (after[key] - value) / value, 2) for key, value in before.items() if value and key in after
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--previous', required=True, type=Path)
    parser.add_argument('--installer', required=True, type=Path)
    args = parser.parse_args()
    compare(args.previous.resolve(), args.installer.resolve())
