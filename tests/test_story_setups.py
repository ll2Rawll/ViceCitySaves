"""Xbox story setups, using the project's fake storage, synthetic slots and test keys."""
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_xbox_place_152 import Cloud, KEYS, X, story_jsav, app, template
from xbox_cloud.common import ToolError
from xbox_cloud.controller import Controller


class StorySetups(Cloud):
    def setUp(self):
        super().setUp()
        self.c.download()
        self.target, self.source = self.c.saves
        self.body = dict(name='Night Drive', batch=self.c.batch.name, confirmed=True,
                         source=self.source['container'], target=self.target['container'])

    def raw(self, save):
        return (self.c.batch / save['dataPath']).read_bytes()

    def test_copy_preserves_source_and_uses_both_titles(self):
        before, old = self.raw(self.source), self.raw(self.target)
        self.c.story_setup(self.body)
        built = self.raw(self.target)
        self.assertEqual(self.raw(self.source), before)
        self.assertEqual((self.c.batch / self.target['original']).read_bytes(), old)
        payload, h = X.decode(built, KEYS)
        self.assertEqual(payload, X.decode(before, KEYS)[0])
        self.assertEqual((h.title, h.index, h.slot, h.autosave), ('VCS - Night Drive', 3, 'SARC0003', 0))
        self.assertAlmostEqual(h.percent, 99)
        header = (self.c.batch / self.target['headerPath']).read_bytes()
        self.assertTrue(X.check_save_game_header(header, built))
        self.assertEqual(X.read_save_game_header(header)['title'], h.title)
        self.assertEqual(self.c.public()['pendingSlots'], [self.target['container']])
        self.assertEqual(self.c.storage.writes, [])
        self.c.upload()
        self.assertEqual(self.c.storage.writes, [self.target['container']])
        self.assertEqual(self.c.transfer['status'], 'verified')
        self.c.upload(restore=True)
        self.assertEqual(self.raw(self.c.saves[0]), old)

    def test_edited_snapshot_survives_reopen(self):
        self.c.story_setup(self.body)
        self.c.open_editor()
        slot = next(s for s in app.STATE['slots'] if s['xboxContainer'] == self.target['container'])
        path = Path(app.STATE['session']) / 'edited' / slot['inner']
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(story_jsav(444))
        slot['modified'] = True
        self.c.sync()
        self.c.leave_editor()
        again = Controller(app)
        try:
            self.assertEqual(again.saves[0]['title'], 'VCS - Night Drive')
            self.assertTrue(again.saves[0]['replaced']['storySetup'])
            self.assertEqual(X.decode(self.raw(self.target), KEYS)[0], story_jsav(444))
        finally:
            again.close()

    def test_require_explicit_spare_confirmation_and_fresh_download(self):
        before = self.raw(self.target)
        for change in [dict(batch='stale'),dict(confirmed=False),dict(source=self.body['target']),
                       dict(source=self.body['target'],target=self.body['source']),dict(target='unknown'),
                       dict(name='a\x00b'),dict(name=' '),dict(name='x'*29),dict(name='<img>'),
                       dict(hour=True),dict(hour=24),dict(early=True),dict(fuel='false')]:
            with self.subTest(change=change), self.assertRaises(ToolError):
                self.c.story_setup(dict(self.body, **change))
        self.assertEqual(self.raw(self.target), before)
        self.assertEqual(self.c.storage.writes, [])
        self.assertEqual(self.c.pending(), [])

    def test_pending_edit_or_staged_copy_is_protected(self):
        self.c.story_setup(self.body)
        before = self.raw(self.target)
        with self.assertRaisesRegex(ToolError, 'xbox_setup_spare'):
            self.c.story_setup(dict(self.body, name='Other'))
        self.assertEqual(self.raw(self.target), before)

    def test_untracked_manual_edit_is_protected(self):
        changed = X.encode(story_jsav(55), template(X.XBOX, slot='SARC0003', index=3), KEYS)
        (self.c.batch / self.target['dataPath']).write_bytes(changed)
        with self.assertRaisesRegex(ToolError, 'xbox_setup_spare'):
            self.c.story_setup(self.body)
        self.assertEqual(self.raw(self.target), changed)

    def test_existing_gameplay_writers_and_documented_codes_only(self):
        from cheatdata import CHEATS
        before = self.raw(self.source)
        with patch.object(app.savedit, 'apply', return_value=(story_jsav(777), [])) as edit:
            self.c.story_setup(dict(self.body, hour=0, fuel=True, codes=True, looks=True))
        source, opts = edit.call_args.args
        self.assertEqual(source, X.decode(before, KEYS)[0])
        self.assertEqual(opts['world']['time'], dict(hour=0, minute=0))
        self.assertTrue(opts['garage']['refuelAll'])
        self.assertEqual(opts['charLooks']['lucia']['preset'], 'mandy')
        grant = opts['completion']['cheats']
        self.assertEqual(len(set(grant['cheats'])), 61)
        self.assertFalse(grant['story_flag'])
        self.assertNotIn('%08x' % next(u for n, u, _, _ in CHEATS if n=='Super Jump'), grant['cheats'])
        self.assertEqual(X.decode(self.raw(self.target), KEYS)[0], story_jsav(777))

    def test_unsupported_combination_leaves_copy_unstaged(self):
        before = self.raw(self.target)
        with self.assertRaises(ToolError):
            self.c.story_setup(dict(self.body, fuel=True, codes=True))
        self.assertEqual(self.raw(self.target), before)
        self.assertFalse(self.c.pending())
