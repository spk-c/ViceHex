"""Regression tests for the release archive verifier."""
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from check_release import verify


class ReleaseVerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.package = self.root / 'ViceHex-1.36.1-windows-x64-desktop.zip'
        self.checksum = self.root / (self.package.name + '.sha256')

    def make_archive(self, name='ViceHex/ViceHex.exe'):
        with zipfile.ZipFile(self.package, 'w') as archive:
            archive.writestr(name, b'synthetic fixture')
        self.checksum.write_text(hashlib.sha256(self.package.read_bytes()).hexdigest() + '  ' + self.package.name + '\n', encoding='ascii')

    def test_valid(self):
        self.make_archive()
        self.assertEqual(verify(self.root, '1.36.1'), [self.package])

    def test_wrong_version(self):
        self.make_archive()
        with self.assertRaisesRegex(ValueError, 'Unexpected package name'):
            verify(self.root, '1.36.2')

    def test_bad_digest(self):
        self.make_archive()
        self.checksum.write_text('0' * 64 + '  ' + self.package.name, encoding='ascii')
        with self.assertRaisesRegex(ValueError, 'Checksum mismatch'):
            verify(self.root, '1.36.1')

    def test_bad_archive_path(self):
        self.make_archive('../outside')
        with self.assertRaisesRegex(ValueError, 'Unsafe archive path'):
            verify(self.root, '1.36.1')

    def test_missing_platforms(self):
        self.make_archive()
        with self.assertRaisesRegex(ValueError, 'Expected exactly three'):
            verify(self.root, '1.36.1', all_platforms=True)
