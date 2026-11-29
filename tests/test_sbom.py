"""Tests for archive-linked Python build inventories."""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from build_sbom import build_bom
from check_release import verify_sbom


class BuildInventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.archive = Path(self.temp.name) / 'ViceHex-1.36.2-windows-x64-desktop.zip'
        self.archive.write_bytes(b'synthetic archive')
        self.revision = 'a' * 40
        self.dependencies = [SimpleNamespace(metadata={'Name': name}, version='1.0')
                             for name in ('cryptography', 'psutil', 'PyInstaller')]
        self.path = self.archive.with_name(self.archive.name + '.cdx.json')

    def write_bom(self):
        bom = build_bom(self.archive, self.dependencies, self.revision)
        self.path.write_text(json.dumps(bom), encoding='utf-8')
        return bom

    def test_inventory(self):
        bom = self.write_bom()
        self.assertEqual(len(bom['components']), 3)
        verify_sbom(self.archive, self.revision)

    def test_archive_changed(self):
        self.write_bom()
        self.archive.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'Invalid build inventory'):
            verify_sbom(self.archive)

    def test_revision_changed(self):
        self.write_bom()
        with self.assertRaisesRegex(ValueError, 'Invalid build inventory'):
            verify_sbom(self.archive, 'b' * 40)

    def test_missing_dependency(self):
        self.dependencies.pop()
        self.write_bom()
        with self.assertRaisesRegex(ValueError, 'Missing expected build dependencies'):
            verify_sbom(self.archive)
