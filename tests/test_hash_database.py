import tempfile
import unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
import hash_database as hd
from test_local_analysis import fixture

class HashDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        for path,content in {
            'save/json_keys.tsv':'hash\tname\tconfidence\tsource\ndeadbeef\tExample\tlikely\tfixture\n',
            'community/hashes_d.tsv':'hash\tnames\tsources\ndeadbeef\tOtherName\tcommunity\n',
            'community-gpl/hashes.tsv':'hash\tnames\tsources\ndeadbeef\tThirdName\tgpl\n',
            'natives/natives.tsv':'hash\tnames\tconfidence\n0x1234567890ABCDEF\tSET_PLAYER_INVINCIBLE\tlikely\n',
        }.items():
            f=self.root/'data'/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(content,encoding='utf-8')
        self.db=hd.Database(self.root)
    def test_normalize(self):
        self.assertEqual(hd.normalize('$0xDEADBEEF'),'deadbeef')
        self.assertEqual(hd.normalize('0x1234567890ABCDEF'),'1234567890abcdef')
        with self.assertRaises(ValueError):hd.normalize('wrong')
    def test_collision_sources(self):
        r=self.db.lookup('DEADBEEF')['matches']
        self.assertEqual(len(r),3)
        self.assertEqual({x['category'] for x in r},{'save','community','community-gpl'})
    def test_native(self):
        r=self.db.lookup('0x1234567890ABCDEF')['matches'][0]
        self.assertEqual(r['evidenceClass'],'native-not-save')
        self.assertEqual(self.db.focus()['total'],1)
    def test_search_limit(self):
        r=self.db.search('name',1)
        self.assertEqual(r['total'],2)
        self.assertTrue(r['truncated'])
    def test_save_match(self):
        f=self.root/'sample.jsav';f.write_bytes(fixture())
        r=self.db.analyze([f])
        self.assertEqual(r['unknownKeys'],1)
        self.assertEqual(r['saveSpecificKeys'],1)
        self.assertEqual(r['unresolvedKeys'],0)

if __name__=='__main__':unittest.main()
