"""Synthetic tests for filling a known, existing empty checking account."""
import json
import unittest

from test_stash import fixture, item, change, encode, m, stash


def empty_fixture(mismatch=False, missing_root=False, missing_box=False, ledger_mismatch=False,
                  foreign=False, duplicate_stat=False, unregistered=False):
    ents,secs,gaps,head,tail=m._load(fixture())
    ii=m._sec(ents,m.SEC_INV); si=m._sec(ents,m.SEC_STAT); li=m._sec(ents,m.SEC_LEDGER)
    root=json.loads(secs[ii])
    inv=root['$0x7a47cb05']['$0xd3f59a5e']['$0x789bdd41'][0]
    rows=[(10,0,m.ACCOUNTS['bank'][0],0,1),
          (11,1,m.BIG_BOXES[0][0] if foreign else m.CHECKING_BOXES[0][0],m.BOX_SLOT,1),
          (15,0,stash.WALLET_PARENT,m.BOX_SLOT,1),(16,2,m.MONEY_CAT,m.CASH_SLOT,50)]
    if missing_root:rows[0]=(10,0,9876,0,1)
    if missing_box:rows[1]=(11,1,1234,m.BOX_SLOT,1)
    main={k:list(col) for k,col in zip((m.K_GUID,m.K_PARENT,m.K_ITEM,m.K_SLOT,m.K_QTY),zip(*rows))}
    main[m.K_FLAG]=[False]*len(rows)
    inv[m.K_MAIN]=main
    inv[m.K_PARENTS]=[0,10,15]
    inv[m.K_ITEMS]=[(r<<4)|1 for r in range(len(rows)) if not(unregistered and r==1)]
    secs[ii]=encode(root)
    stats=json.loads(secs[si]);table=stats['$0x7a47cb05']['$0x0635cbd9']['$0x97232209']
    vals=table['$0x450ce2f0']['$data'];vals[:3]=[50,0,51 if mismatch else 50]
    if duplicate_stat:
        table['$0x92f37a48']['$data'][3]=262
        table['$0x46be9d78']['$data'][3]=2
    secs[si]=encode(stats)
    ledger=json.loads(secs[li]);last=ledger['$0x24d043f2']['$0x6296c122']['$0x45a134ec'][m.LEDGER_CHECKING][0]
    last[m.K_DELTA]=0;last[m.K_BALANCE]=1 if ledger_mismatch else 0
    secs[li]=encode(ledger)
    return m._rebuild(head,ents,secs,gaps,tail,0)


class EmptyBankTests(unittest.TestCase):
    def test_fill_existing_account(self):
        b=empty_fixture();bank=item(b,'bank')
        self.assertTrue(bank['emptyAccount'])
        self.assertEqual(bank['max'],15000)
        result,_=m.patch(b,[change(b,'bank',12000)])
        self.assertEqual(item(result,'bank')['value'],12000)
        self.assertFalse(item(result,'bank').get('emptyAccount',False))
        self.assertEqual(m.scan(result)['stats'][:3],[50,12000,12050])
        self.assertEqual(m.scan(result)['ledger_last']['balance'],12000)
        self.assertEqual(item(result,'cash')['value'],50)
        v=m._inventory(m._load(result)[1][0],0)
        self.assertEqual(len(v['guid']),5)
        self.assertEqual(v['items_n'],5)
        self.assertEqual(v['item'][:4],m._inventory(m._load(b)[1][0],0)['item'])
        self.assertEqual(v['item'][-1],m.MONEY_CAT)
        self.assertEqual(item(b,'bank')['value'],0)
        self.assertEqual(m._load(result)[1][-1],m._load(b)[1][-1])

    def test_refuse_unsupported_structures(self):
        for flag in ('mismatch','missing_root','missing_box','ledger_mismatch','foreign','duplicate_stat','unregistered'):
            with self.subTest(flag=flag):
                b=empty_fixture(**{flag:True})
                self.assertFalse(any(x.get('emptyAccount') for x in m.scan(b)['items']))

    def test_noop(self):
        b=empty_fixture()
        self.assertEqual(m.patch(b,[change(b,'bank',0)]),(b,[]))

    def test_bounds_and_types(self):
        b=empty_fixture()
        for value in (True,1.5,'100',-1,15001):
            with self.subTest(value=value),self.assertRaises(m.SaveError):
                m.patch(b,[change(b,'bank',value)])

    def test_combined_money_refused(self):
        b=empty_fixture()
        with self.assertRaisesRegex(m.SaveError,'empty_account_profile'):
            m.patch(b,[change(b,'bank',500),change(b,'cash',100)])
