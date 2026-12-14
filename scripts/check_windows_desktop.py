"""Exercise the installed native window, embedded renderer and Windows dialogs.

CDP is enabled only by the test process's WebView2 environment variable. The
shipping app does not set a debugging port or enable developer tools.
"""
import ctypes
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from ctypes import wintypes
from pathlib import Path, PureWindowsPath
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


def wait_js(page, expression, timeout=30):
    """Poll in the page's execution context without eval(), which the editor CSP blocks."""
    cdp = page.context.new_cdp_session(page)
    deadline = time.monotonic() + timeout
    try:
        while True:
            result = cdp.send('Runtime.evaluate', {'expression': expression, 'returnByValue': True, 'awaitPromise': True})
            assert 'exceptionDetails' not in result, result.get('exceptionDetails')
            if result['result'].get('value'):
                return
            if time.monotonic() >= deadline:
                raise TimeoutError('Desktop page condition was not reached: ' + expression)
            time.sleep(0.2)
    finally:
        cdp.detach()


def runtime_modules(paths):
    """Return Python and CLR runtime DLLs, ignoring native WebView2 and OS libraries."""
    names = {PureWindowsPath(p).name.lower() for p in paths}
    return {name for name in names if re.fullmatch(r'python\d*t?(_d)?\.dll', name)
            or name in ('python.runtime.dll', 'clr.dll', 'coreclr.dll', 'mscorwks.dll', 'clrjit.dll')}


def process_metrics(exe, host, engine):
    """Verify the window and interpreter are separate processes in this installation."""
    import psutil

    assert Path(host.exe()) == exe and Path(engine.exe()) == exe.with_name('ViceCityEngine.exe')
    assert engine.ppid() == host.pid
    assert '--no-browser' in engine.cmdline()
    instances = {p.pid for p in psutil.process_iter(['exe'])
                 if p.info['exe'] and Path(p.info['exe']) in (exe, exe.with_name('ViceCityEngine.exe'))}
    assert instances == {host.pid, engine.pid}, 'Expected one host and one engine in this installation'
    host_modules = [m.path for m in host.memory_maps()]
    assert host_modules and not runtime_modules(host_modules), 'Desktop process loaded Python or .NET'
    assert runtime_modules(m.path for m in engine.memory_maps()), 'Missing bundled interpreter in the engine'
    renderers = 0
    for child in host.children(recursive=True):
        try:
            if child.name().lower() == 'msedgewebview2.exe':
                renderers += 1
        except psutil.NoSuchProcess:
            continue
    assert renderers, 'No embedded WebView2 process in the desktop process tree'
    return {'hostProcesses': 1, 'engineProcesses': 1, 'webView2Processes': renderers,
            'hostWorkingSetBytes': host.memory_info().rss, 'engineWorkingSetBytes': engine.memory_info().rss,
            'hostPythonOrClrModules': sorted(runtime_modules(host_modules))}


def reload_with_native_assets(page):
    """Check a real WebView2 subresource, since fetch() intentionally uses the engine."""
    asset = '/coast/coast.js'
    with page.expect_response(lambda response: urlsplit(response.url).path == asset
                              and response.request.resource_type == 'script') as loaded:
        document = page.reload()
    assert document.ok and 'x-vicecitysaves-asset' not in document.headers
    script = loaded.value
    assert script.ok and script.headers.get('x-vicecitysaves-asset') == 'embedded'
    assert script.headers['content-type'].split(';')[0] == 'text/javascript'
    assert script.headers['x-content-type-options'] == 'nosniff'
    assert script.headers['cross-origin-resource-policy'] == 'same-origin'
    assert script.headers['cache-control'] == 'no-store'
    assert script.body() == (ROOT / 'ui' / asset.lstrip('/')).read_bytes(), 'Rust served stale UI bytes'
    assert page.evaluate("""async url => {
        const response = await fetch(url, {cache: 'no-store'});
        return response.ok && !response.headers.has('x-vicecitysaves-asset');
    }""", script.url), 'Explicit editor requests should use the authenticated engine'


def check_coast_start(page):
    """Verify WebView2 can render the packaged design, including local art and CSS."""
    from audit_ui_controls import COAST
    from playwright.sync_api import expect
    wait_js(page, "document.readyState === 'complete' && document.fonts.status === 'loaded'")
    assets = page.evaluate("""async () => {
        const root = document.documentElement;
        const image = document.querySelector('img[src="coast/bay.webp"]');
        await image.decode();
        return {
            design: root.dataset.design,
            palette: getComputedStyle(root).getPropertyValue('--coast-bg').trim(),
            width: image.naturalWidth,
            scripts: [...document.scripts].filter(s => s.src).map(s => new URL(s.src).pathname),
            styles: [...document.querySelectorAll('link[rel=stylesheet]')]
                .filter(s => s.href.includes('/coast/') && !s.disabled && s.sheet?.cssRules.length)
                .map(s => new URL(s.href).pathname),
            overflow: root.scrollWidth - innerWidth
        };
    }""")
    assert assets['design'] == 'coast' and assets['palette'] and assets['width'] > 0, assets
    assert assets['overflow'] <= 1, assets
    for name in COAST:
        if name.endswith(('.js', '.css')):
            group = 'scripts' if name.endswith('.js') else 'styles'
            assert '/' + name in assets[group], 'Design asset did not load: ' + name
    # Decode every scene in WebView2. Restore user-facing defaults before editing.
    def verify_scene(name, path):
        expect(page.locator(f'[data-coast-scene="{name}"]')).to_have_attribute('aria-pressed', 'true')
        image = page.locator('.coast-hero img.coast-bay')
        expect(image).to_have_attribute('src', path)
        assert image.evaluate("async el => { await el.decode(); return el.naturalWidth; }") > 0

    # Observe the actual transitions at the scene change. Sampling a fixed
    # number of milliseconds later misses short animations on slow runners.
    page.emulate_media(reduced_motion='no-preference')
    expect(page.locator('html')).to_have_attribute('data-motion', 'full')
    transitions = page.evaluate_handle("""() => {
        const samples = {};
        const root = document.documentElement;
        const observer = new MutationObserver(() => {
            samples[root.dataset.scene] = document.getAnimations().map(a => a.id);
            if (root.dataset.scene === 'midnight') observer.disconnect();
        });
        observer.observe(root, {attributes: true, attributeFilter: ['data-scene']});
        return samples;
    }""")
    motion = page.locator('#coast-motion')
    for name in ('daybreak', 'midnight'):
        page.locator(f'[data-coast-scene="{name}"]').click()
        verify_scene(name, f'coast/{name}.webp')
    samples = transitions.json_value()
    transitions.dispose()
    assert {'coast-scene', 'coast-light', 'coast-ray'} <= set(samples['daybreak']), samples
    assert {'coast-scene', 'coast-light', 'coast-star'} <= set(samples['midnight']), samples
    page.emulate_media(reduced_motion='reduce')
    expect(page.locator('html')).to_have_attribute('data-motion', 'off')
    expect(page.locator('.coast-previous')).to_have_count(0)
    page.emulate_media(reduced_motion='no-preference')
    expect(page.locator('html')).to_have_attribute('data-motion', 'full')
    motion.click()
    page.locator('[data-coast-mode=off]').click()
    expect(page.locator('html')).to_have_attribute('data-motion', 'off')
    expect(page.locator('.coast-previous')).to_have_count(0)
    sound = page.locator('#coast-sound')
    original = sound.get_attribute('aria-pressed')
    assert original in ('true', 'false')
    changed = 'false' if original == 'true' else 'true'
    sound.click()
    expect(sound).to_have_attribute('aria-pressed', changed)
    page.locator('#ap-pill').click()
    page.locator('label[for="ap-size-200"]').click()
    page.keyboard.press('Escape')
    reload_with_native_assets(page)
    page.locator('.vc-open-save[data-act="open-local-pick"]').wait_for(timeout=30000)
    expect(page.locator('html')).to_have_attribute('data-text-size', '200')
    assert page.evaluate("parseFloat(getComputedStyle(document.documentElement).fontSize)") >= 32
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    expect(sound).to_have_attribute('aria-pressed', changed)
    verify_scene('midnight', 'coast/midnight.webp')
    expect(page.locator('html')).to_have_attribute('data-motion', 'off')
    page.locator('[data-coast-scene=sunset]').click()
    verify_scene('sunset', 'coast/bay.webp')
    motion.click()
    expect(page.locator('[data-coast-mode=off]')).to_have_attribute('aria-pressed', 'true')
    page.locator('[data-coast-mode=full]').click()
    page.locator('#ap-pill').click()
    page.locator('label[for="ap-size-100"]').click()
    page.keyboard.press('Escape')
    expect(page.locator('html')).not_to_have_attribute('data-text-size', '200')
    sound.click()
    expect(sound).to_have_attribute('aria-pressed', original)


def check_editor_controls(page, cash):
    """Edit, review and save using the installed app's controls."""
    from audit_ui_controls import baseline
    from playwright.sync_api import expect
    controls = baseline()['controls']
    page.locator('#task-money').wait_for(timeout=30000)
    for target in controls['tasks']:
        key, tab, sub = target.split(':')
        task = page.locator('#task-' + key)
        expect(task).to_be_visible()
        expect(task).to_have_attribute('data-tab', tab)
        if sub:
            expect(task).to_have_attribute('data-sub', sub)
    for section in controls['moreTools']:
        expect(page.locator(f'[data-act="tab"][data-tab="{section}"]').first).to_be_visible()
    page.locator('.tool-row [data-tab="missions"]').click()
    expect(page.locator('#ms-tab-1 .ms-stop-c b')).to_have_text('1', timeout=15000)
    page.locator('#ms-tab-2').click()
    expect(page.locator('#ms-ch')).to_have_attribute('aria-labelledby', 'ms-tab-2')
    assert not page.evaluate('window.ViceCityDesktop.hasUnsavedChanges()')
    page.locator('[data-edit-nav] [data-tab="money"]').click()
    for section in controls['sections']:
        expect(page.locator(f'[data-edit-nav] [data-act="tab"][data-tab="{section}"]')).to_be_visible()
    # Even a horizontally scrolled editor index must be reachable by keyboard.
    tabs = page.locator('[data-edit-nav] [role="tab"]')
    tabs.first.press('End')
    expect(tabs.last).to_be_focused()
    expect(tabs.last).to_be_in_viewport()
    tabs.last.press('Home')
    expect(tabs.first).to_be_focused()
    expect(tabs.first).to_be_in_viewport()
    field = page.locator(f'input[data-edit="money"][data-inv="{cash["inv"]}"][data-idx="{cash["idx"]}"]')
    expect(field).to_have_value(str(cash['value']))
    field.fill('501')
    field.press('Tab')
    review = page.locator('#pending [data-act="review"]')
    expect(review).to_be_in_viewport()
    review.click()
    expect(page.locator('#pending .review')).to_contain_text('501')
    review.click()
    save = page.locator('#pending [data-act="save"]')
    expect(save).to_be_in_viewport()
    save.click()
    expect(page.locator('#pending [data-act="local-export"]')).to_be_in_viewport(timeout=30000)
    # Keep this check independent of whether the short confirmation is still visible.
    expect(page.locator('.mg3-wait:visible')).to_have_count(0)
    expect(page.locator('#passed .vm-copy strong')).to_have_text('Edits saved')
    expect(page.locator('#passed .vm-info')).to_have_text('On this computer')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    return field


def connect_webview(playwright, process, debug_port):
    from playwright.sync_api import Error

    deadline = time.monotonic() + 90
    while True:
        assert process.poll() is None, 'Desktop process stopped before its window loaded.'
        try:
            browser = playwright.chromium.connect_over_cdp(f'http://127.0.0.1:{debug_port}', timeout=2500)
            break
        except Error:
            if time.monotonic() > deadline:
                raise TimeoutError('Embedded WebView2 did not start.')
            time.sleep(0.2)
    context = browser.contexts[0]
    # Playwright's CDP attachment enables allowAndName downloads, which
    # bypasses WebView2's DownloadStarting/Save As handler and silently
    # writes UUID-named files. Restore normal app behavior before export.
    browser.new_browser_cdp_session().send('Browser.setDownloadBehavior', {'behavior': 'default'})
    page = context.pages[0] if context.pages else context.wait_for_event('page', timeout=30000)
    # Windows starts with the console chooser. No account or console is connected.
    page.locator('[data-sgpm-choice="playstation"]').wait_for(timeout=30000)
    wait_js(page, "typeof window.ViceCityDesktop?.hasUnsavedChanges === 'function'", timeout=45)
    page.locator('[data-sgpm-choice="xbox"]').wait_for(timeout=30000)
    page.locator('.sgpm-local[data-act="open-local-pick"]').wait_for(timeout=30000)
    wait_js(page, "!document.hidden && document.readyState === 'complete' && document.fonts.status === 'loaded'")
    return page


def check_private_session(page):
    origin = page.evaluate('location.origin')
    assert urlsplit(origin).hostname == '127.0.0.1'
    assert page.evaluate("!location.search && !document.cookie.includes('sg_session_')")
    cookies = page.context.cookies(origin)
    name = f'sg_session_{urlsplit(origin).port}'
    assert any(c['name'] == name and c['httpOnly'] and c['sameSite'] == 'Strict' for c in cookies)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        opener.open(origin + '/api/state', timeout=5)
    except urllib.error.HTTPError as error:
        assert error.code == 403
    else:
        raise AssertionError('Private desktop API accepted a request without its session cookie.')


def check_export(page, pid, source, sample):
    import money
    from pywinauto import Desktop
    from pywinauto.timings import wait_until

    def save_as(target, cancel):
        page.locator('#pending [data-act="local-export"]').click()
        dialog = Desktop(backend='win32').window(title='Save As', class_name='#32770', process=pid)
        dialog.wait('visible', timeout=20)
        dialog.set_focus()
        filename = dialog.child_window(control_id=1001, class_name='Edit')
        wait_until(10, 0.2, filename.text_block, value=source.name)
        filename.set_edit_text(str(target))
        # The common dialog can ignore synthetic BM_CLICK while its filename
        # control is updating. Use a real foreground click.
        dialog.child_window(control_id=2 if cancel else 1, class_name='Button').click_input()
        dialog.wait_not('visible', timeout=15)

    expected = bytes(page.evaluate("""async () => {
        const state = await (await fetch('/api/state')).json();
        const query = new URLSearchParams({selectionId: state.selectionId});
        const response = await fetch('/api/local-file?' + query);
        if (!response.ok) throw new Error('Could not read engine export');
        return Array.from(new Uint8Array(await response.arrayBuffer()));
    }"""))
    cancelled = source.with_name('cancelled-SARC0003')
    exported = source.with_name('native-export-é-SARC0003')
    save_as(cancelled, cancel=True)
    assert not cancelled.exists() and source.read_bytes() == sample
    save_as(exported, cancel=False)
    # WebView2 can create the destination before completing the download.
    deadline = time.monotonic() + 20
    while True:
        try:
            if exported.read_bytes() == expected:
                break
        except (FileNotFoundError, PermissionError):
            pass
        if time.monotonic() > deadline:
            raise AssertionError('Native Save As did not write the exact engine export.')
        time.sleep(0.2)
    assert not cancelled.exists()
    assert next(item for item in money.scan(exported.read_bytes())['items'] if item['kind'] == 'cash')['value'] == 501
    assert source.read_bytes() == sample


def check_editor_quit(page, process, engine):
    """The editor confirms in JavaScript, then the service exits before the host."""
    def click_quit(confirm):
        prompts = []

        def answer(dialog):
            prompts.append((dialog.type, dialog.message))
            if confirm:
                dialog.accept()
            else:
                dialog.dismiss()

        page.once('dialog', answer)
        page.locator('#quit').click()
        assert len(prompts) == 1 and prompts[0][0] == 'confirm' and 'ViceCitySaves' in prompts[0][1], prompts

    click_quit(confirm=False)
    assert process.poll() is None and engine.is_running()
    assert page.evaluate("fetch('/api/state').then(r=>r.json()).then(s=>s.canQuit)")
    with page.expect_response(lambda r: urlsplit(r.url).path == '/api/quit' and r.request.method == 'POST') as quit_request:
        click_quit(confirm=True)
    assert quit_request.value.status == 200
    assert process.wait(timeout=20) == 0, 'The host treated a confirmed editor Quit as an error'


def check_desktop(exe, base, env, version):
    import psutil
    from PIL import ImageGrab
    from playwright.sync_api import expect, sync_playwright
    from pywinauto import Desktop
    from pywinauto.timings import wait_until

    output = ROOT / 'build_out' / 'release'
    user32 = ctypes.WinDLL('user32', use_last_error=True)
    user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    user32.FindWindowW.restype = wintypes.HWND
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsIconic.argtypes = [wintypes.HWND]
    user32.ShowWindowAsync.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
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

    def screenshot(page, hwnd, name):
        # Let pending entry animations finish, without pausing the UI or
        # depending on the machine completing them in a fixed number of frames.
        wait_js(page, """document.fonts.status === 'loaded' &&
            document.getAnimations().every(a => a.playState !== 'running' ||
                !Number.isFinite(a.effect.getComputedTiming().endTime))""")
        rect = wintypes.RECT()
        assert user32.GetWindowRect(hwnd, ctypes.byref(rect))
        ImageGrab.grab(bbox=(rect.left, rect.top, rect.right, rect.bottom)).save(output / name)

    def confirm_close(hwnd, pid, cancel):
        assert user32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE
        confirmation = Desktop(backend='win32').window(title='Unsaved changes', class_name='#32770', process=pid)
        confirmation.wait('visible', timeout=10)
        confirmation.set_focus()
        confirmation.child_window(control_id=2 if cancel else 1, class_name='Button').click_input()
        confirmation.wait_not('visible', timeout=10)

    native_env = dict(env)
    native_env.pop('SAVEGARAGE_NO_BROWSER', None)

    @contextmanager
    def launch():
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            debug_port = sock.getsockname()[1]
        native_env['WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS'] = f'--remote-debugging-port={debug_port}'
        with sync_playwright() as playwright:
            children = set()
            started = time.perf_counter()
            process = subprocess.Popen([str(exe)], cwd=base, env=native_env)
            try:
                page = connect_webview(playwright, process, debug_port)
                hwnd = user32.FindWindowW('ViceCitySaves.Desktop', 'ViceCitySaves')
                assert hwnd, 'Missing native desktop window'
                wait_until(10, 0.1, lambda: bool(user32.IsWindowVisible(hwnd)))
                ready_ms = round((time.perf_counter() - started) * 1000)
                owner = wintypes.DWORD()
                assert user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
                assert owner.value == process.pid, 'The native window must belong to the Rust host'
                engines = owned_engines(process.pid)
                assert len(engines) == 1
                engine = engines[0]
                # Capture the process tree before the parent exits. It is no
                # longer discoverable from the parent PID after a normal close.
                children.update(psutil.Process(process.pid).children(recursive=True))
                assert engine in children
                yield page, hwnd, process, engine, ready_ms
                assert process.poll() is not None
                engine.wait(timeout=10)
            except Exception:
                ImageGrab.grab().save(output / 'windows-failure.png')
                print('Completed desktop checks:', checks)
                print('Visible desktop windows:', [(w.window_text(), w.process_id())
                      for w in Desktop(backend='win32').windows(visible_only=True)])
                raise
            finally:
                if process.poll() is None:
                    try:
                        children.update(psutil.Process(process.pid).children(recursive=True))
                    except psutil.NoSuchProcess:
                        pass
                    process.kill()
                    process.wait(timeout=10)
                _, alive = psutil.wait_procs(children, timeout=10)
                for child in alive:
                    child.kill()
                assert not alive, 'Desktop process left a service or renderer running.'

    before_browsers = browser_pids()
    checks = []
    with launch() as (page, hwnd, process, engine, ready_ms):
        metrics = process_metrics(exe, psutil.Process(process.pid), engine)
        metrics['launchToChooserMs'] = ready_ms
        checks.append('One native window host without Python or CLR owns a separate engine and embedded WebView2')
        page.locator('.sgpm-vodka[data-act="vodka-pick"]').wait_for(timeout=15000)
        checks.append('The Windows chooser offers both consoles, local files and VODKA')
        screenshot(page, hwnd, 'windows-chooser.png')
        page.locator('[data-sgpm-choice="playstation"]').click()
        page.locator('.vc-open-save[data-act="open-local-pick"]').wait_for(timeout=30000)
        state = page.evaluate("fetch('/api/state').then(r=>r.json())")
        assert state['application'] == 'ViceCitySaves' and state['appVersion'] == version
        assert state['shell'] == 'windows/1.0'
        screenshot(page, hwnd, 'windows-desktop.png')
        assert not (browser_pids() - before_browsers), 'The app opened an external browser.'
        checks.append('Dedicated ViceCitySaves window renders the editor without launching a browser')

        check_coast_start(page)
        checks.append('WebView2 decodes all three waterfront scenes and retains scene, motion, 200% text and interface sound settings after reload')
        checks.append('Rust serves the original Coast script byte-for-byte. Scene transitions and lights respect reduced motion')
        check_private_session(page)
        checks.append('Private desktop API rejects requests outside its authenticated window')

        assert user32.ShowWindowAsync(hwnd, 6)  # SW_MINIMIZE
        wait_until(10, 0.1, lambda: bool(user32.IsIconic(hwnd)))
        subprocess.run([str(exe)], cwd=base, env=native_env, timeout=30, check=True)
        wait_until(10, 0.1, lambda: user32.IsWindowVisible(hwnd) and not user32.IsIconic(hwnd))
        wait_js(page, '!document.hidden')
        assert engine.is_running() and process.poll() is None
        assert owned_engines(process.pid) == [engine]
        process_metrics(exe, psutil.Process(process.pid), engine)
        checks.append('Second launch restores the minimized window and reuses its running engine')

        sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'engine')]
        import money
        from test_platforms import money_jsav
        import synth
        import tasks
        from test_xboxsave import SCRIPT, jsav_like, section
        # Exercise Missions in the installed app with one completed story record.
        sections = synth.sections(money_jsav())
        ledger = sections.pop(money.SEC_LEDGER)
        history = {tasks.K_RECORDS: [{tasks.K_ID: 0x62131f35, tasks.K_TYPE: 1}]}
        story = section(SCRIPT, tasks.SEC_COMPLETION, {tasks.SCRIPT_INNER: history})
        sample = jsav_like(list(sections.items()), [(money.SEC_LEDGER, ledger), (tasks.SEC_COMPLETION, story)])
        source = base / 'SARC0003'
        source.write_bytes(sample)
        # Exercise the editor's real file input and platform detection.
        page.locator('.vc-open-save[data-act="open-local-pick"]').click()
        page.locator('input[data-local-open]').first.set_input_files(str(source))
        wait_js(page, "fetch('/api/state').then(r=>r.json()).then(s=>s.localEdit && s.slots.length)")
        cash = next(item for item in money.scan(sample)['items'] if item['kind'] == 'cash')
        money_input = check_editor_controls(page, cash)
        wait_js(page, "fetch('/api/state').then(r=>r.json()).then(s=>s.job.status==='done')")
        screenshot(page, hwnd, 'windows-editor.png')
        checks.append('Missions reads the synthetic completion record and switches chapters without staging edits')
        checks.append('The dashboard and editor index expose every original section. Review and Save apply the cash edit')
        check_export(page, process.pid, source, sample)
        checks.append('Native Save As suggests the extensionless slot name. Cancel writes no file and Save exports exact bytes without changing the original')

        # The engine keeps original values alongside applied edits. Pick a
        # value different from both the original 500 and saved 501.
        money_input.fill('777')
        wait_js(page, 'window.ViceCityDesktop.hasUnsavedChanges()')
        confirm_close(hwnd, process.pid, cancel=True)
        assert process.poll() is None and engine.is_running()
        expect(money_input).to_have_value('777')
        assert page.evaluate('window.ViceCityDesktop.hasUnsavedChanges()')
        money_input.fill('501')
        wait_js(page, '!window.ViceCityDesktop.hasUnsavedChanges()')
        checks.append('Native close warns about unsaved edits. Cancel keeps the draft and editor open')

        page.locator('#coast-motion').click()
        page.locator('[data-coast-mode=subtle]').click()
        expect(page.locator('html')).to_have_attribute('data-motion', 'subtle')
        assert user32.PostMessageW(hwnd, 0x0010, 0, 0)  # normal title-bar close
        assert process.wait(timeout=20) == 0
    checks.append('Closing the native window ends its owned editor service and renderer')

    with launch() as (page, hwnd, process, engine, ready_ms):
        metrics['relaunchToChooserMs'] = ready_ms
        page.emulate_media(reduced_motion='no-preference')
        expect(page.locator('html')).to_have_attribute('data-motion', 'subtle')
        assert page.evaluate("localStorage.getItem('save-garage-platform') === null")
        page.locator('#coast-motion').click()
        page.locator('[data-coast-mode=off]').click()
        page.reload()
        expect(page.locator('html')).to_have_attribute('data-motion', 'off')
        checks.append('Motion preference survives a restart and remains editable. Console selection stays session-local')
        page.locator('.sgpm-local[data-act="open-local-pick"]').click()
        page.locator('input[data-local-open]').first.set_input_files(str(source))
        page.locator('#task-money').click()
        field = page.locator(f'input[data-edit="money"][data-inv="{cash["inv"]}"][data-idx="{cash["idx"]}"]')
        expect(field).to_have_value(str(cash['value']))
        field.fill('777')
        wait_js(page, 'window.ViceCityDesktop.hasUnsavedChanges()')
        confirm_close(hwnd, process.pid, cancel=False)
        assert process.wait(timeout=20) == 0
        assert source.read_bytes() == sample
    checks.append('Confirming an unsaved close exits without modifying the source')

    with launch() as (page, _, process, engine, _):
        page.emulate_media(reduced_motion='no-preference')
        expect(page.locator('html')).to_have_attribute('data-motion', 'off')
        page.locator('[data-coast-scene=daybreak]').click()
        expect(page.locator('.coast-hero img.coast-bay')).to_have_attribute('src', 'coast/daybreak.webp')
        check_editor_quit(page, process, engine)
    checks.append('Cancel keeps the editor running. Confirming Quit exits the service and host cleanly')

    # Stop a fully initialized host independently of normal window cleanup.
    with launch() as (page, hwnd, process, engine, _):
        expect(page.locator('[data-coast-scene=daybreak]')).to_have_attribute('aria-pressed', 'true')
        expect(page.locator('.coast-hero img.coast-bay')).to_have_attribute('src', 'coast/daybreak.webp')
        checks.append('Waterfront lighting changed before Quit is restored on the next launch')
        process_metrics(exe, psutil.Process(process.pid), engine)
        process.kill()
        process.wait(timeout=10)
    checks.append('Forced desktop termination ends the editor and embedded renderer processes')
    return checks, metrics
