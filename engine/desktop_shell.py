"""ViceCitySaves' own Windows window, backed by a private, owned editor process."""
import json
import os
import queue
import secrets
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path
from urllib.parse import urlsplit


def external_url(url):
    """Only ordinary web links can leave the editor window."""
    parsed = urlsplit(url)
    return parsed.scheme in ('http', 'https') and bool(parsed.hostname) and not parsed.username and not parsed.password


def internal_url(url, origin):
    # Export uses blob URLs created by this editor. Let WebView2 deliver them
    # to its native Save As handler, while rejecting blobs from other origins.
    target = url[5:] if url.startswith('blob:') else url
    parsed = urlsplit(target)
    expected = urlsplit(origin)
    return (parsed.scheme, parsed.netloc) == (expected.scheme, expected.netloc)


class Backend:
    def __init__(self, base):
        self.base = Path(base)
        self.process = self.job = self.log = None
        self.token = secrets.token_urlsafe(32)
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            self.port = sock.getsockname()[1]
        self.origin = f'http://127.0.0.1:{self.port}'
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def request(self, path, body=None, timeout=2):
        req = urllib.request.Request(self.origin + path, data=body,
                                     headers={'X-SaveGarage-Token': self.token, 'Content-Type': 'application/json',
                                              'Origin': self.origin})
        with self.opener.open(req, timeout=timeout) as response:
            return json.load(response)

    def start(self):
        import desktop_startup
        from windows_lifecycle import ProcessJob
        self.log = desktop_startup.open_log()
        env = dict(os.environ, SAVEGARAGE_DESKTOP='1', SAVEGARAGE_NO_BROWSER='1',
                   SAVEGARAGE_HOST='127.0.0.1', SAVEGARAGE_PORT=str(self.port),
                   SAVEGARAGE_ALLOW='127.0.0.0/8', SAVEGARAGE_TOKEN=self.token,
                   SAVEGARAGE_SHELL='windows/1.0', SAVEGARAGE_LIFELINE='stdin')
        command = [sys.executable]
        if not getattr(sys, 'frozen', False):
            command += [str(self.base / 'engine' / 'main.py')]
        command += ['--no-browser']
        try:
            self.process = subprocess.Popen(command, env=env, cwd=self.base,
                                            stdin=subprocess.PIPE, stdout=self.log, stderr=self.log,
                                            creationflags=0x08000000)
            self.job = ProcessJob(self.process)
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                if self.process.poll() is not None:
                    raise RuntimeError('The editor service stopped during startup. See startup.log.')
                try:
                    state = self.request('/api/state', timeout=0.5)
                    if state.get('application') == 'ViceCitySaves':
                        return
                except (OSError, ValueError):
                    pass
                time.sleep(0.1)
            raise TimeoutError('The editor service did not become ready. See startup.log.')
        except BaseException:
            self.stop()
            raise

    def stop(self):
        if self.process is not None:
            if self.process.poll() is None:
                try:
                    self.request('/api/quit', b'{}')
                except (OSError, ValueError):
                    pass
                if self.process.stdin:
                    self.process.stdin.close()
                try:
                    self.process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait(timeout=5)
            if self.process.stdin and not self.process.stdin.closed:
                self.process.stdin.close()
        if self.job:
            self.job.close()
            self.job = None
        if self.log:
            self.log.close()
            self.log = None


def close_decision(state, unsaved):
    if state.get('job', {}).get('status') == 'running':
        return 'busy'
    return 'confirm' if unsaved else 'close'


def unsaved_changes(window):
    result = queue.Queue(maxsize=1)
    def evaluate():
        try:
            # pywebview's high-level evaluate_js wraps expressions in eval(),
            # which our editor CSP intentionally forbids. The pinned WebView2
            # backend executes this fixed expression directly, without eval.
            result.put(window.native.browser.evaluate_js(
                'Boolean(window.ViceCityDesktop?.hasUnsavedChanges())', True))
        except Exception as error:
            result.put(error)
    threading.Thread(target=evaluate, daemon=True).start()
    value = result.get(timeout=3)
    if isinstance(value, Exception):
        raise value
    return bool(value)


def run(base):
    from windows_lifecycle import single_window, own_desktop_process_tree
    with single_window() as first:
        if not first:
            return
        own_desktop_process_tree()
        import webview
        backend = Backend(base)
        backend.start()
        approved = threading.Event()
        checking = threading.Lock()
        user_data = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'ViceCitySaves'
        webview.settings['ALLOW_DOWNLOADS'] = True
        webview.settings['ALLOW_FILE_URLS'] = False
        webview.settings['SHOW_DEFAULT_MENUS'] = False
        # Handle new windows ourselves so file:, shell: and other schemes never
        # reach ShellExecute. The editor stays in its own window.
        webview.settings['OPEN_EXTERNAL_LINKS_IN_BROWSER'] = False
        window = webview.create_window('ViceCitySaves', backend.origin + '/?sg_token=' + backend.token,
                                       width=1280, height=800, min_size=(900, 600),
                                       background_color='#120e18', text_select=True)

        def close_requested():
            if approved.is_set():
                return True
            if checking.acquire(blocking=False):
                threading.Thread(target=check_close, daemon=True).start()
            return False  # return to the UI loop before evaluate_js/dialog calls

        def check_close():
            try:
                if backend.process.poll() is not None:
                    approved.set()
                    window.destroy()
                    return
                state = backend.request('/api/state')
                unsaved = unsaved_changes(window)
                decision = close_decision(state, unsaved)
                if decision == 'busy':
                    window.create_confirmation_dialog('Save operation in progress',
                                                      'Please wait for the current operation to finish, then close ViceCitySaves.')
                    return
                if decision == 'confirm' and not window.create_confirmation_dialog(
                        'Unsaved changes', 'Close ViceCitySaves without saving your current edits?'):
                    return
                approved.set()
                window.destroy()
            except Exception:
                # A service that has stopped must not trap the window. When the
                # service is alive, ask before closing if the page cannot answer.
                if backend.process.poll() is not None or window.create_confirmation_dialog(
                        'Close ViceCitySaves?', 'The editor could not confirm its state. Close the app?'):
                    approved.set()
                    window.destroy()
            finally:
                checking.release()

        def configure_window():
            # before_show runs on the UI thread after controls exist and before
            # the first navigation is dispatched by the Windows message loop.
            form = window.native
            browser = form.browser.webview
            from System.Windows.Forms import Screen
            area = Screen.FromControl(form).WorkingArea
            form.Width = min(form.Width, max(900, area.Width - 32))
            form.Height = min(form.Height, max(600, area.Height - 32))
            form.CenterToScreen()

            def navigate(_sender, args):
                target = str(args.Uri)
                if not internal_url(target, backend.origin) and target != 'about:blank':
                    args.Cancel = True
                    if external_url(target):
                        threading.Thread(target=webbrowser.open, args=(target,), daemon=True).start()

            browser.NavigationStarting += navigate
            # Retain the delegate for the lifetime of the managed control.
            window._vcs_navigation = navigate
            try:
                import ctypes
                from ctypes import wintypes
                fn = ctypes.windll.dwmapi.DwmSetWindowAttribute
                fn.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
                dark = ctypes.c_int(1)
                fn(wintypes.HWND(form.Handle.ToInt64()), 20, ctypes.byref(dark), ctypes.sizeof(dark))
            except (AttributeError, OSError):
                pass

        def monitor():
            if not window.events.loaded.wait(45) and not approved.is_set():
                window.create_confirmation_dialog('The app window could not load',
                                                  'Close ViceCitySaves and run the latest setup to repair the window component.')
                approved.set()
                window.destroy()
                return
            backend.process.wait()
            if not approved.is_set():
                approved.set()
                window.destroy()

        window.events.initialized += lambda renderer: renderer == 'edgechromium'
        window.events.before_show += configure_window
        window.events.closing += close_requested
        try:
            webview.start(monitor, gui='edgechromium', debug=False, private_mode=False,
                          storage_path=str(user_data / 'webview'))
            if not window.events.shown.is_set():
                raise RuntimeError('WebView2 could not create the app window. Run the latest setup to repair it.')
        finally:
            approved.set()
            backend.stop()
