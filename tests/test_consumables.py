"""Synthetic tests for quantity edits and donor-backed inventory additions."""
import json
import struct
import unittest
from test_ammo_add import inv,g,m
import featurelib as fl
import consumables as c
import savedit
import offline_save

PILLS=m.joaat('consumable_pocket_pills_001')

def fixture(duplicate=False,wrong_slot=False,damaged=False):
    invs=[inv('lucia'),inv('jason')]
    def add(n,h,slot,qty,guid):
        x=invs[n];col=x[m.K_MAIN];row=len(col[g.G]['$data'])
        for key,value in ((g.G,guid),(g.P,0),(g.I,h),(g.S,slot),(g.Q,qty)):
            col[key]['$data'].append(value)
        col[g.F].append(False);x[m.K_ITEMS]['$data'].append((row<<4)|1)
    add(0,PILLS,c.POCKET_SLOT if not wrong_slot else 1,2,31)
    add(1,c.PARACHUTE,c.TOOL_SLOT,1,32)
    if duplicate:add(0,PILLS,c.POCKET_SLOT,2,33)
    if damaged:invs[1][m.K_ITEMS]['$data'].pop()
    txt=json.dumps({c.PATH[0]:{c.PATH[1]:{c.PATH[2]:invs}}},separators=(',',':')).encode()
    other=b'{"unrelated":true}'
    header=bytearray(b'JSAV'+struct.pack('<III',3,2,0)+b'\0'*40)
    struct.pack_into('<IIIII',header,16,m.SEC_INV,1,0,len(header),len(txt))
    struct.pack_into('<IIIII',header,36,0x12345678,1,0,len(header)+len(txt),len(other))
    return bytes(header)+txt+other+b'\0'*4

def opts(b):return c.options(savedit.section(b,m.SEC_INV))
def edit(r,value):
    return {k:r[k] for k in ('inv','idx','id','slot','guid','value')}|{'newValue':value}

class ConsumableTests(unittest.TestCase):
    def test_roundtrip(self):
        b=fixture();rows=opts(b)
        self.assertEqual(len(rows),3)
        requests=[edit(r,r['max']) for r in rows]
        out,log=savedit.apply(b,{'inventoryItems':requests})
        self.assertEqual(len(log),3)
        self.assertEqual(savedit.section(out,0x12345678),savedit.section(b,0x12345678))
        _,invs,views=c._profiles(savedit.section(out,m.SEC_INV))
        for n in (0,1):
            main=invs[n][m.K_MAIN]
            items=m._data(main[m.K_ITEM]);qty=m._data(main[m.K_QTY])
            self.assertEqual(qty[items.index(PILLS)],4)
            self.assertEqual(qty[items.index(c.PARACHUTE)],1)

    def test_refusals(self):
        b=fixture();r=next(x for x in opts(b) if not x['missing'])
        for val in (0,5,True,'4',1.5):
            with self.subTest(val=val),self.assertRaises(savedit.SaveError):
                c.apply(b,[edit(r,val)])
        req=edit(r,4);req['guid']='bad'
        with self.assertRaisesRegex(savedit.SaveError,'stale_item'):c.apply(b,[req])
        with self.assertRaisesRegex(savedit.SaveError,'bad_request'):c.apply(b,[edit(r,4),edit(r,4)])
        self.assertFalse(any(x['id']==f'{PILLS:08x}' for x in opts(fixture(duplicate=True))))
        self.assertFalse(any(x['id']==f'{PILLS:08x}' for x in opts(fixture(wrong_slot=True))))
        self.assertFalse(opts(fixture(damaged=True)))

    def test_noop_and_offline(self):
        b=fixture();rows=opts(b)
        self.assertEqual(c.apply(b,[edit(r,r['value']) for r in rows]),(b,[]))
        out,report=offline_save.edit(b,{'inventoryItems':[edit(r,r['max']) for r in rows]})
        self.assertTrue(report['verified'])
        self.assertFalse(any(r['missing'] for r in opts(out)))
