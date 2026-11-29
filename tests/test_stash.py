"""Synthetic tests for the conservative existing bed-stash profile."""
import json
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
import money as m
import stash


def encode(obj):
    return json.dumps(obj, separators=(',', ':')).encode()


def fixture(amount=1000, cash=50, ambiguous=False, registered=True, mismatch=False):
    # Rows: bank root, existing checking box, currency; stash container,
    # its currency; optional wallet container and cash.
    rows = [(10, 0, m.ACCOUNTS['bank'][0], 0, 1),
            (11, 1, m.CHECKING_BOXES[0][0], m.BOX_SLOT, 1),
            (12, 2, m.MONEY_CAT, m.CHECKING_BOXES[0][1], 500),
            (13, 0, stash.STASH_PARENT, m.BOX_SLOT, 1),
            (14, 3, m.MONEY_CAT, m.CASH_SLOT, amount)]
    parents = [0, 10, 11, 13]
    if cash is not None:
        parents.append(15)
        rows.extend([(15, 0, stash.WALLET_PARENT, m.BOX_SLOT, 1),
                     (16, 4, m.MONEY_CAT, m.CASH_SLOT, cash)])
    main = {k: list(col) for k, col in zip((m.K_GUID,m.K_PARENT,m.K_ITEM,m.K_SLOT,m.K_QTY),zip(*rows))}
    main[m.K_FLAG] = [False]*len(rows)
    inv = {m.K_MAIN:main,m.K_ITEMS:[(r<<4)|1 for r in range(len(rows)) if registered or r!=4],m.K_PARENTS:parents}
    ids=[0]*3274; owners=[0]*3274; vals=[0]*3274
    ids[:3]=[265,262,274];owners[:3]=[1]*3
    vals[:3]=[cash or 0,500,(cash or 0)+500+amount+int(mismatch)]
    if ambiguous:
        ids[3:6]=[265,262,274];owners[3:6]=[2]*3;vals[3:6]=vals[:3]
    stat={'$0x450ce2f0':{'$data':vals},'$0x92f37a48':{'$data':ids},'$0x46be9d78':{'$data':owners}}
    ledger={m.LEDGER_CHECKING:[{m.K_ENTRY:1,m.K_OWNER:0xc0000002,m.K_DELTA:500,m.K_BALANCE:500}],m.LEDGER_SAVINGS:[]}
    sections=[(m.SEC_INV,encode({'$0x7a47cb05':{'$0xd3f59a5e':{'$0x789bdd41':[inv]}}})),
              (m.SEC_STAT,encode({'$0x7a47cb05':{'$0x0635cbd9':{'$0x97232209':stat}}})),
              (m.SEC_LEDGER,encode({'$0x24d043f2':{'$0x6296c122':{'$0x45a134ec':ledger}}})),
              (0x12345678,encode({'untouched':True}))]
    out=bytearray(b'JSAV'+struct.pack('<III',3,len(sections),0)+b'\0'*(20*len(sections)))
    for i,(h,data) in enumerate(sections):
        struct.pack_into('<IIIII',out,16+20*i,h,1,0,len(out),len(data));out+=data
    return bytes(out+b'\0'*4)


def item(data, kind):
    return next(x for x in m.scan(data)['items'] if x['kind']==kind)


def change(data, kind='stash', value=2000):
    row=item(data,kind)
    return dict(inv=row['inv'],idx=row['idx'],value=row['value'],newValue=value)


class StashTests(unittest.TestCase):
    def test_roundtrip(self):
        original=fixture()
        self.assertEqual(item(original,'stash')['value'],1000)
        self.assertFalse(item(original,'stash')['readOnly'])
        result,log=m.patch(original,[change(original)])
        self.assertEqual(item(result,'stash')['value'],2000)
        self.assertEqual(m.scan(result)['stats'][:3],[50,500,2550])
        self.assertEqual(item(result,'bank')['value'],500)
        self.assertEqual(item(result,'cash')['value'],50)
        self.assertEqual(m.scan(original)['stats'][:3],[50,500,1550])
        self.assertEqual(m._load(result)[1][2:],m._load(original)[1][2:])
        self.assertEqual(log[0]['kind'],'stash')

    def test_stash_only_without_wallet(self):
        b=fixture(cash=None)
        result,_=m.patch(b,[change(b,value=20000)])
        self.assertEqual(m.scan(result)['stats'][:3],[0,500,20500])

    def test_ambiguous_mirrors_refused(self):
        b=fixture(cash=None,ambiguous=True)
        self.assertTrue(item(b,'stash')['readOnly'])
        with self.assertRaisesRegex(m.SaveError,'read_only'):m.patch(b,[change(b)])

    def test_unregistered_refused(self):
        b=fixture(registered=False)
        self.assertTrue(item(b,'stash')['readOnly'])
        with self.assertRaisesRegex(m.SaveError,'read_only'):m.patch(b,[change(b)])

    def test_mismatch_refused(self):
        b=fixture(mismatch=True)
        self.assertTrue(item(b,'stash')['readOnly'])

    def test_bank_and_cash_readonly(self):
        b=fixture()
        for kind in ('bank','cash'):
            self.assertTrue(item(b,kind)['readOnly'])
            with self.assertRaisesRegex(m.SaveError,'read_only'):m.patch(b,[change(b,kind)])

    def test_bounds_and_types(self):
        b=fixture()
        for value in (True,1.5,'100',-1,20001):
            with self.subTest(value=value),self.assertRaises(m.SaveError):m.patch(b,[change(b,value=value)])

    def test_noop_and_stale(self):
        b=fixture()
        self.assertEqual(m.patch(b,[change(b,value=1000)]),(b,[]))
        c=change(b);c['value']=999
        with self.assertRaisesRegex(m.SaveError,'stale_item'):m.patch(b,[c])

    def test_combined_money_refused(self):
        b=fixture()
        with self.assertRaisesRegex(m.SaveError,'stash_profile'):m.patch(b,[change(b),change(b,'bank')])
