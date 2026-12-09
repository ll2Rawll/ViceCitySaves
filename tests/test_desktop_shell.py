"""Desktop lifecycle decisions and real process ownership on Windows."""
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
import desktop_shell as shell
import main


class DesktopShell(unittest.TestCase):
    def test_packaged_windows_defaults_to_own_window(self):
        self.assertTrue(main.desktop_requested(True, 'nt', []))
        self.assertTrue(main.desktop_requested(True, 'nt', ['--open']))
        self.assertFalse(main.desktop_requested(True, 'nt', ['--no-browser']))
        self.assertFalse(main.desktop_requested(True, 'nt', ['--mod', 'poc.dt_download']))
        self.assertFalse(main.desktop_requested(False, 'nt', []))
        self.assertFalse(main.desktop_requested(True, 'posix', []))

    def test_active_save_operation_blocks_closing(self):
        self.assertEqual(shell.close_decision({'job': {'status': 'running'}}, False), 'busy')
        self.assertEqual(shell.close_decision({'job': {'status': 'running'}}, True), 'busy')

    def test_only_unsaved_changes_need_confirmation(self):
        self.assertEqual(shell.close_decision({'job': {'status': 'done'}}, True), 'confirm')
        self.assertEqual(shell.close_decision({'job': {'status': 'idle'}}, False), 'close')

    def test_external_links_reject_non_web_schemes_and_credentials(self):
        for url in ['https://github.com/ll2Rawll/ViceCitySaves', 'https://login.live.com/']:
            self.assertTrue(shell.external_url(url))
        for url in ['file:///C:/Windows/notepad.exe', 'javascript:alert(1)', 'shell:AppsFolder',
                    'https://user:password@example.com', '//example.com', 'data:text/html,x']:
            self.assertFalse(shell.external_url(url))

    def test_close_query_preserves_failures_for_confirmation(self):
        window = Mock()
        window.native.browser.evaluate_js.return_value = True
        self.assertTrue(shell.unsaved_changes(window))
        window.native.browser.evaluate_js.return_value = False
        self.assertFalse(shell.unsaved_changes(window))
        window.native.browser.evaluate_js.side_effect = RuntimeError('renderer stopped')
        with self.assertRaisesRegex(RuntimeError, 'renderer stopped'):
            shell.unsaved_changes(window)

    def test_exports_allow_only_the_current_editors_blob_origin(self):
        origin = 'http://127.0.0.1:1234'
        self.assertTrue(shell.internal_url(origin + '/api/state', origin))
        self.assertTrue(shell.internal_url('blob:' + origin + '/export-id', origin))
        for target in ['blob:http://127.0.0.1:9999/x', 'blob:https://example.com/x',
                       'blob:null/x', 'file:///C:/save', origin + '.example.com/x']:
            self.assertFalse(shell.internal_url(target, origin))

    def test_each_backend_has_its_own_secret(self):
        first, second = shell.Backend('.'), shell.Backend('.')
        self.assertNotEqual(first.token, second.token)
        self.assertGreaterEqual(len(first.token), 32)
        self.assertTrue(first.origin.startswith('http://127.0.0.1:'))
        first.stop()
        first.stop()

    @unittest.skipUnless(os.name == 'nt', 'Windows job objects')
    def test_closing_owner_job_ends_the_real_child(self):
        from windows_lifecycle import ProcessJob
        process = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])
        try:
            job = ProcessJob(process)
            self.assertIsNone(process.poll())
            job.close()
            job.close()
            process.wait(timeout=10)
            self.assertIsNotNone(process.returncode)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=10)


if __name__ == '__main__':
    unittest.main()
