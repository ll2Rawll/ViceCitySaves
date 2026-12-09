"""Desktop startup errors and identity: a running upstream app is not this fork."""
import errno
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
import desktop_startup
import app


class DesktopStartup(unittest.TestCase):
    def test_conflicting_port_has_actionable_message(self):
        message = desktop_startup.error_message(OSError(errno.EADDRINUSE, 'in use'))
        self.assertIn('--port 7284', message)
        self.assertIn('Close the other copy', message)

    def test_log_is_rotated_in_user_folder(self):
        with tempfile.TemporaryDirectory(prefix='VCS user ') as folder, patch.dict(os.environ, {'LOCALAPPDATA': folder}):
            with desktop_startup.open_log() as log:
                log.write('x' * (1024 * 1024 + 1))
            with desktop_startup.open_log() as log:
                log.write('new launch')
            self.assertEqual(desktop_startup.log_path().read_text(), 'new launch')
            self.assertEqual(desktop_startup.log_path().with_suffix('.previous.log').stat().st_size, 1024 * 1024 + 1)

    def check_identity(self, payload):
        with patch('urllib.request.build_opener') as opener:
            opener.return_value.open.return_value = io.BytesIO(json.dumps(payload).encode())
            return app.already_running()

    def test_second_launch_recognizes_vicecitysaves(self):
        self.assertTrue(self.check_identity({'application': 'ViceCitySaves', 'titles': []}))

    def test_does_not_open_a_running_save_garage_instead(self):
        self.assertFalse(self.check_identity({'titles': []}))
        self.assertFalse(self.check_identity({'application': 'SomethingElse', 'titles': []}))

    def test_invalid_response_is_not_our_app(self):
        self.assertFalse(self.check_identity([]))


if __name__ == '__main__':
    unittest.main()
