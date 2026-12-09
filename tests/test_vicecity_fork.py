"""The fork must never be replaced by an upstream binary update after distribution."""
import pathlib
import sys
import tempfile
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'engine'))
import updater

class ForkUpdates(unittest.TestCase):
    def test_marker_blocks_install_without_git_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            (root / 'VICECITYSAVES.json').write_text('{"name":"ViceCitySaves"}')
            layout = updater.detect(root, '1.56.0', False)
            self.assertEqual(layout.mode, 'notify')
            self.assertEqual(layout.why, 'checkout')
            self.assertIsNone(layout.install)
