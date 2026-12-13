"""Exercise the installed native window, embedded renderer and Windows dialogs.

CDP is enabled only by the test process's WebView2 environment variable. The
shipping app does not set a debugging port or enable developer tools.
"""
import ctypes
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from ctypes import wintypes
from pathlib import Path


def check_desktop(exe, base, env, version):
    import psutil
    from PIL import ImageGrab
    from playwright.sync_api import sync_playwright
    from pywinauto import Desktop

    root = Path(__file__).resolve().parents[1]
    user32 = ctypes.WinDLL('user32', use_last_error=True)
    user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    user32.FindWindowW.restype = wintypes.HWND
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]

    def browser_pids():
        return {p.pid for p in psutil.process_iter(['name'])
                if (p.info['name'] or '').lower() in ('msedge.exe', 'chrome.exe', 'firefox.exe', 'iexplore.exe')}

    def owned_engines(pid):
        result = []
        for child in psutil.Process(pid).children(recursive=True):
            try:
                if '--no-browser' in child.cmdline():
                    result.append(child)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        return result

    before_browsers = browser_pids()
    native_env = dict(env)
    native_env.pop('SAVEGARAGE_NO_BROWSER', None)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        debug_port = sock.getsockname()[1]
    native_env['WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS'] = f'--remote-debugging-port={debug_port}'
    process = subprocess.Popen([str(exe)], cwd=base, env=native_env)
    checks = []
    engine = None
    try:
        with sync_playwright() as playwright:
            deadline = time.monotonic() + 90
            while True:
                assert process.poll() is None, 'Desktop process stopped before its window loaded.'
                try:
                    browser = playwright.chromium.connect_over_cdp(f'http://127.0.0.1:{debug_port}', timeout=2500)
                    break
                except Exception:
                    if time.monotonic() > deadline:
                        raise TimeoutError('Embedded WebView2 did not start.')
                    time.sleep(0.5)
            context = browser.contexts[0]
            # Playwright's CDP attachment enables allowAndName downloads, which
            # bypasses WebView2's DownloadStarting/Save As handler and silently
            # writes UUID-named files. Restore normal app behavior before export.
            browser.new_browser_cdp_session().send('Browser.setDownloadBehavior', {'behavior': 'default'})
            page = context.pages[0] if context.pages else context.wait_for_event('page', timeout=30000)
            cdp = context.new_cdp_session(page)

            def evaluate(expression, *args):
                if args:
                    expression = '(' + expression + ')(' + json.dumps(args[0]) + ')'
                result = cdp.send('Runtime.evaluate', {'expression': expression, 'returnByValue': True, 'awaitPromise': True, 'userGesture': True})
                assert 'exceptionDetails' not in result, result.get('exceptionDetails')
                return result['result'].get('value')

            def wait_js(expression, timeout=30):
                deadline = time.monotonic() + timeout
                while not evaluate(expression):
                    if time.monotonic() > deadline:
                        raise TimeoutError('Desktop page condition was not reached.')
                    time.sleep(0.2)

            wait_js('Boolean(window.ViceCityDesktop)', timeout=45)
            # Windows starts with the console chooser. Choose the ordinary local
            # file route; no console/account connection is made by this test.
            page.locator('[data-sgpm-choice="playstation"]').wait_for(timeout=30000)
            page.locator('.sgpm-local[data-act="open-local-pick"]').wait_for(timeout=30000)
            checks.append('The Windows console chooser also offers opening a save directly from this computer')
            page.locator('[data-sgpm-choice="playstation"]').click()
            page.locator('.vc-open-save[data-act="open-local-pick"]').wait_for(timeout=30000)
            page.wait_for_timeout(1000)  # let the console chooser's exit animation finish
            state = evaluate("fetch('/api/state').then(r=>r.json())")
            assert state['application'] == 'ViceCitySaves' and state['appVersion'] == version
            assert state['shell'] == 'windows/1.0'
            hwnd = user32.FindWindowW(None, 'ViceCitySaves')
            assert hwnd, 'Native ViceCitySaves window not found.'
            rect = wintypes.RECT()
            assert user32.GetWindowRect(hwnd, ctypes.byref(rect))
            ImageGrab.grab(bbox=(rect.left, rect.top, rect.right, rect.bottom)).save(root / 'build_out/release/windows-desktop.png')
            assert not (browser_pids() - before_browsers), 'The app opened an external browser.'
            checks.append('Dedicated ViceCitySaves window renders the editor without launching a browser')

            origin = evaluate('location.origin')
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            try:
                opener.open(origin + '/api/state', timeout=5)
            except urllib.error.HTTPError as error:
                assert error.code == 403
            else:
                raise AssertionError('Private desktop API accepted a request without its session cookie.')
            checks.append('Private desktop API rejects requests outside its authenticated window')

            engines = owned_engines(process.pid)
            assert len(engines) == 1
            engine = engines[0]
            subprocess.run([str(exe)], cwd=base, env=native_env, timeout=30, check=True)
            assert engine.is_running() and process.poll() is None
            assert len(owned_engines(process.pid)) == 1
            checks.append('Second launch activates the existing app instead of starting another engine')

            sys.path.insert(0, str(root / 'tests'))
            from test_platforms import money_jsav
            import money
            sample = money_jsav()
            source = base / 'SARC0003'
            source.write_bytes(sample)
            # Exercise the editor's real file input and platform detection.
            page.locator('.vc-open-save[data-act="open-local-pick"]').click()
            page.locator('input[data-local-open]').first.set_input_files(str(source))
            wait_js("fetch('/api/state').then(r=>r.json()).then(s=>s.localEdit && s.slots.length)")
            opened = evaluate("fetch('/api/state').then(r=>r.json())")
            cash = next(item for item in money.scan(sample)['items'] if item['kind'] == 'cash')
            change = {'inv': cash['inv'], 'idx': cash['idx'], 'kind': 'cash',
                      'value': cash['value'], 'newValue': 501}
            body = {'slot': opened['slots'][0]['file'], 'selectionId': opened['selectionId'], 'money': [change]}
            evaluate("body => fetch('/api/patch', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}).then(r=>r.json())", body)
            wait_js("fetch('/api/state').then(r=>r.json()).then(s=>s.job.status==='done')")
            exported = base / 'native-export-SARC0003'
            # Use the same blob-download path as the editor's Export button.
            evaluate("""async selection => {
                const response = await fetch('/api/local-file?selectionId=' + selection);
                const url = URL.createObjectURL(await response.blob());
                const link = document.createElement('a');
                link.href = url; link.download = 'SARC0003'; document.body.append(link); link.click(); link.remove();
            }""", opened['selectionId'])
            # Common Win32 dialogs are owned by the form. UI Automation nests
            # them under the form instead of exposing a Desktop-level window.
            dialog = Desktop(backend='win32').window(title='Save As', class_name='#32770', process=process.pid)
            dialog.wait('visible', timeout=20)
            dialog.set_focus()
            dialog.child_window(control_id=1001, class_name='Edit').set_edit_text(str(exported))
            # The Windows common dialog can ignore synthetic BM_CLICK while
            # its filename control is updating. Use a real foreground click.
            dialog.child_window(control_id=1, class_name='Button').click_input()
            dialog.wait_not('visible', timeout=15)
            deadline = time.monotonic() + 15
            while not exported.exists() and time.monotonic() < deadline:
                time.sleep(0.2)
            assert exported.exists(), 'Native Save As did not write the export.'
            assert next(item for item in money.scan(exported.read_bytes())['items'] if item['kind'] == 'cash')['value'] == 501
            assert source.read_bytes() == sample
            checks.append('Embedded file import, save edit and native Save As export preserve the original file')

            page.locator('[data-act="tab"][data-tab="money"]').first.click()
            money_input = page.locator(f'input[data-edit="money"][data-inv="{cash["inv"]}"][data-idx="{cash["idx"]}"]')
            # The engine keeps original values alongside applied edits. Pick a
            # value different from both the original 500 and saved 501; adding
            # one to the original would merely reproduce the already-saved edit.
            money_input.fill('777')
            wait_js('window.ViceCityDesktop.hasUnsavedChanges()')
            user32.PostMessageW(hwnd, 0x0010, 0, 0)
            confirmation = Desktop(backend='win32').window(title='Unsaved changes', class_name='#32770', process=process.pid)
            confirmation.wait('visible', timeout=10)
            confirmation.set_focus()
            confirmation.child_window(control_id=2, class_name='Button').click_input()
            confirmation.wait_not('visible', timeout=10)
            assert process.poll() is None
            money_input.fill('501')
            wait_js('!window.ViceCityDesktop.hasUnsavedChanges()')
            checks.append('Native close warns about unsaved edits; Cancel keeps the editor open')

            user32.PostMessageW(hwnd, 0x0010, 0, 0)  # normal title-bar close
            assert process.wait(timeout=20) == 0
            engine.wait(timeout=10)
            checks.append('Closing the native window ends its owned editor service')
    except Exception:
        ImageGrab.grab().save(root / 'build_out/release/windows-failure.png')
        print('Completed desktop checks:', checks)
        print('Visible desktop windows:', [(w.window_text(), w.process_id()) for w in Desktop(backend='win32').windows(visible_only=True)])
        raise
    finally:
        try:
            children = psutil.Process(process.pid).children(recursive=True)
        except psutil.NoSuchProcess:
            children = []
        if process.poll() is None:
            process.kill()
            process.wait(timeout=10)
        if engine is not None:
            try:
                engine.wait(timeout=10)
            except psutil.TimeoutExpired:
                engine.kill()
                raise AssertionError('Desktop process left its engine running.')
        _, alive = psutil.wait_procs(children, timeout=10)
        for child in alive:
            child.kill()
        assert not alive, 'Desktop process left an embedded renderer running.'
    # Verify forced host termination independently of normal window cleanup.
    process = subprocess.Popen([str(exe)], cwd=base, env=native_env)
    engine = None
    try:
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            assert process.poll() is None
            candidates = owned_engines(process.pid)
            if candidates and user32.FindWindowW(None, 'ViceCitySaves'):
                engine = candidates[0]
                break
            time.sleep(0.3)
        assert engine is not None
        children = psutil.Process(process.pid).children(recursive=True)
        process.kill()
        process.wait(timeout=10)
        engine.wait(timeout=10)
        _, alive = psutil.wait_procs(children, timeout=10)
        assert not alive, 'Forced close left a desktop child process running.'
        checks.append('Forced desktop termination ends the editor and embedded renderer processes')
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=10)
        if engine is not None and engine.is_running():
            engine.kill()
    return checks
