import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
import local_analysis as la

def fixture(value=1):
    raw=json.dumps({'$0x0834e1d0':value,'$0xdeadbeef':True}).encode()
    return b'JSAV'+struct.pack('<III',0,1,0)+struct.pack('<IIIII',0xe528fe31,0,0,36,len(raw))+raw

class AnalysisTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(la.load(fixture())[0xe528fe31][2]['$0x0834e1d0'],1)
    def test_reject_invalid(self):
        for bad in (b'JSAV',b'nope'*20,fixture()[:35],fixture()[:-1]):
            with self.subTest(bad=bad[:16]),self.assertRaises(ValueError):
                la.load(bad)
    def test_overlap(self):
        data=bytearray(fixture());struct.pack_into('<I',data,28,12)
        with self.assertRaises(ValueError): la.load(data)
    def test_compare(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/'a',Path(d)/'b';a.write_bytes(fixture());b.write_bytes(fixture(2))
            row=la.compare(a,b)['changedSections'][0]
            self.assertEqual(row['changes'],1)
            self.assertEqual(row['samples'][0]['label'],['fHealth'])
            self.assertEqual(la.compare(a,a)['unchangedSections'],1)
            self.assertTrue(la.compare(a,b,0)['changedSections'][0]['truncated'])
    def test_hex(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/'a';a.write_bytes(fixture())
            self.assertIn('4a 53 41 56',la.hexview(a,0,4))
            with self.assertRaises(ValueError):la.hexview(a,-1)
    def test_copy_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/'a',Path(d)/'b';a.write_bytes(fixture())
            with patch('savedit.apply',return_value=(fixture(2),[{'what':'test'}])):
                la.edit_copy(a,b,{'world':{'health':2}})
                self.assertEqual(a.read_bytes(),fixture())
                self.assertEqual(b.read_bytes(),fixture(2))
                with self.assertRaises(FileExistsError):la.edit_copy(a,b,{})
                with self.assertRaises(FileExistsError):la.edit_copy(a,a,{})
    def test_inspect(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/'a';a.write_bytes(fixture())
            r=la.inspect(a)
            self.assertEqual(r['unknownKeys'],1)
            self.assertEqual(r['unknown'][0]['hash'],'deadbeef')
            self.assertEqual(r['knownKeys'],1)

if __name__=='__main__':unittest.main()
