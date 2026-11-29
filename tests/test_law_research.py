import json
import struct
import tempfile
import unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
import law_research as lr
import money

class FakeDB:
    def lookup_many(self,values):
        return {v:([{'names':'PrecinctName','category':'community-gpl'}] if v=='cdcc399f' else []) for v in values}

def fixture(value):
    raw=json.dumps({'$0x24d043f2':{'$0x138c815f':{'$0xcdcc399f':{'$data':value}}}}).encode()
    return b'JSAV'+struct.pack('<III',0,1,0)+struct.pack('<IIIII',lr.LAW,0,0,36,len(raw))+raw

class LawResearchTests(unittest.TestCase):
    def test_hash_exact(self):
        self.assertEqual(money.joaat('PrecinctName'),0xcdcc399f)
    def test_compare(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/'a',Path(d)/'b'
            a.write_bytes(fixture('0x00000000'));b.write_bytes(fixture('0x00000001'))
            r=lr.analyze([a,b],FakeDB())
            self.assertEqual(r['distinctScriptLawBlocks'],2)
            self.assertEqual(r['varyingFields'],1)
            self.assertEqual(next(x for x in r['keys'] if x['hash']=='cdcc399f')['exactCaseDatabaseNames'],['PrecinctName'])
            self.assertEqual(a.read_bytes(),fixture('0x00000000'))
    def test_identical(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/'a';a.write_bytes(fixture('0x00000000'))
            r=lr.analyze([a,a],FakeDB())
            self.assertEqual(r['distinctScriptLawBlocks'],1)
            self.assertEqual(r['varyingFields'],0)
    def test_no_files(self):
        with self.assertRaises(ValueError):lr.analyze([],FakeDB())
