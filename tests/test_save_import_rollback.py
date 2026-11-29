"""Failure injection for local save import; no real user data."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from test_upload_ipv6 import app
from poc import dt_local_saves as saves


class ImportRollbackTests(unittest.TestCase):
    def test_import_rollback_and_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target, source = root / 'target', root / 'source'
            target.write_bytes(b'old')
            source.write_bytes(b'new')
            index, entry = root / 'index.json', root / 'entry.json'
            index.write_bytes(b'old index')
            entry.write_bytes(b'old entry')
            def persist(*args):
                index.write_bytes(b'new index')
                entry.write_bytes(b'new entry')
                raise OSError('injected manifest failure')
            with patch.object(saves, 'selected_file', return_value=(1, {}, {}, target)), \
                 patch.object(saves, 'root_manifest', return_value=index), \
                 patch.object(saves, 'entry_manifest', return_value=entry), \
                 patch.object(saves, 'load_manifest', return_value=(1, {})), \
                 patch.object(saves, 'persist_manifest_entry', side_effect=persist):
                with self.assertRaisesRegex(OSError, 'injected'):
                    saves.import_save(root, 1, 'target', source)
                self.assertEqual(target.read_bytes(), b'old')
                self.assertEqual(index.read_bytes(), b'old index')
                self.assertEqual(entry.read_bytes(), b'old entry')
            with patch.object(saves, 'selected_file', return_value=(1, {}, {}, target)), \
                 patch.object(saves, 'root_manifest', return_value=index), \
                 patch.object(saves, 'entry_manifest', return_value=entry), \
                 patch.object(saves, 'load_manifest', return_value=(1, {})), \
                 patch.object(saves, 'persist_manifest_entry'), \
                 patch.object(saves, 'public_entry', return_value={'id': 1}):
                self.assertEqual(saves.import_save(root, 1, 'target', source), {'id': 1})
                self.assertEqual(target.read_bytes(), b'new')
            self.assertEqual(source.read_bytes(), b'new')
            self.assertFalse(list(root.glob('.vicehex-import-*')))

    def test_restore_uses_original_and_retains_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'orig').mkdir()
            (root / 'mod').mkdir()
            original = root / 'orig' / 'fixture'
            original.write_bytes(b'original')
            edits = root / 'mod' / 'fixture.edits.json'
            edits.write_text('{}')
            slot = {'file': 'fixture', 'modified': True, 'applied': {}, 'changes': ['changed']}
            with patch.dict(app.STATE, session=tmp, entryId=1, slots=[slot], readyToUpload=False), \
                 patch.object(app, 'stage'), patch.object(app, 'run_tool') as run:
                app.job_restore()
                run.assert_called_once_with(['poc.dt_local_saves', 'import', str(root / 'lib'), '1',
                                             'fixture', str(original)])
                self.assertTrue(app.STATE['readyToUpload'])
                self.assertFalse(slot['modified'])
                self.assertIsNone(slot['applied'])
                self.assertFalse(edits.exists())
            self.assertEqual(original.read_bytes(), b'original')

    def test_failed_restore_preserves_state_and_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'orig').mkdir()
            (root / 'mod').mkdir()
            original = root / 'orig' / 'fixture'
            original.write_bytes(b'original')
            edits = root / 'mod' / 'fixture.edits.json'
            edits.write_text('{}')
            slot = {'file': 'fixture', 'modified': True, 'applied': {}, 'changes': ['changed']}
            with patch.dict(app.STATE, session=tmp, entryId=1, slots=[slot], readyToUpload=False), \
                 patch.object(app, 'stage'), patch.object(app, 'run_tool', side_effect=OSError('injected')):
                with self.assertRaises(OSError):
                    app.job_restore()
                self.assertTrue(slot['modified'])
                self.assertTrue(edits.exists())
                self.assertFalse(app.STATE['readyToUpload'])
            self.assertEqual(original.read_bytes(), b'original')
