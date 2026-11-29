"""Verify the additional release targets without executing an installer locally."""
import hashlib
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from check_release import verify
from check_installer import verify_installer


class ExtendedReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.version = '1.36.3'

    def checksum(self, path):
        path.with_name(path.name + '.sha256').write_text(
            hashlib.sha256(path.read_bytes()).hexdigest() + '  ' + path.name + '\n', encoding='ascii')

    def make_release(self):
        for target in ('windows-x64', 'macos-arm64', 'macos-x64'):
            path = self.root / f'ViceHex-{self.version}-{target}-desktop.zip'
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr('ViceHex/demo.txt', b'fixture')
            self.checksum(path)
        path = self.root / f'ViceHex-{self.version}-linux-x64-desktop.tar.gz'
        with tarfile.open(path, 'w:gz'):
            pass
        self.checksum(path)
        setup = self.root / f'ViceHex-{self.version}-windows-x64-setup.exe'
        setup.write_bytes(b'MZ fixture, not an actual program')
        self.checksum(setup)
        return setup

    def test_all_four_platforms_and_installer(self):
        self.make_release()
        packages = verify(self.root, self.version, all_platforms=True, extended=True)
        self.assertEqual(len(packages), 4)

    def test_missing_intel_build(self):
        self.make_release()
        (self.root / f'ViceHex-{self.version}-macos-x64-desktop.zip').unlink()
        with self.assertRaisesRegex(ValueError, 'Expected exactly four'):
            verify(self.root, self.version, all_platforms=True, extended=True)

    def test_invalid_installer_hash(self):
        setup = self.make_release()
        setup.write_bytes(b'MZ changed')
        with self.assertRaisesRegex(ValueError, 'checksum mismatch'):
            verify_installer(self.root, self.version)

    def test_invalid_installer_format(self):
        setup = self.make_release()
        setup.write_bytes(b'Not a PE file')
        self.checksum(setup)
        with self.assertRaisesRegex(ValueError, 'not a Windows executable'):
            verify_installer(self.root, self.version)
