"""Synthetic tests for registered vehicle associations and cost-only edits."""
import json
import struct
import unittest
import zlib

from test_ammo_add import inv, cols, g, m
from test_vehicle_blocks import extended
from test_vehicle_editor import change, v
import vehicle_links as vl
import featurelib as fl
import savedit


def fixture(cost=610, duplicate=False, wrong_item=False, damaged=False, wrong_model=False):
    vehicle=extended(ident=3)
    raw=bytearray(v._payload(vehicle))
    struct.pack_into('<I',raw,20,m.joaat('ganado' if wrong_model else 'penumbraff'))
    vehicle[v.BYTES]['$data']=list(raw)
    vehicle[v.CRC]=zlib.crc32(raw)
    invs=[inv('lucia'),inv('jason')]
    for nth in ([0,1] if duplicate else [0]):
        x=invs[nth]
        row={g.G:30,g.P:0,g.I:1234 if wrong_item else vl.PAIRS['penumbraff'],g.S:5678,g.Q:1,g.F:False}
        col=cols(g.MAIN_COLUMNS,[row])
        for key,val in ((vl.SAVE_KEYS,3),(vl.COST,cost),(vl.PRESETS,-1661504236)):
            col[key]={'$content':'int32','$data':[val]}
        x[g.LISTS[1]]=col
        x[m.K_ITEMS]['$data'].append(2)
    if damaged:
        invs[1][m.K_ITEMS]['$data'].pop()
    encode=lambda x:json.dumps(x,separators=(',',':')).encode()
    sections=[(v.SEC,encode({v.PATH[0]:{v.PATH[1]:{v.PATH[2]:[vehicle]}}})),
              (m.SEC_INV,encode({fl.CODE:{fl.key(m.SEC_INV):{g.K_INVS:invs}}})),
              (0x12345678,b'{"unrelated":true}')]
    out=bytearray(b'JSAV'+struct.pack('<III',3,len(sections),0)+b'\0'*(20*len(sections)))
    for i,(h,data) in enumerate(sections):
        struct.pack_into('<IIIII',out,16+20*i,h,1,0,len(out),len(data));out+=data
    return bytes(out+b'\0'*4)


def request(b,old=610):
    return dict(change(b,new=v.read(b)['records'][0]['plate']),resetRepairCost=True,repairCostValue=old)


class VehicleCostTests(unittest.TestCase):
    def test_cost_roundtrip(self):
        b=fixture()
        r=v.read(b)['records'][0]
        self.assertTrue(r['costResettable'])
        self.assertEqual(r['inventoryLinks'][0]['presetHash'],f'{-1661504236 & 0xffffffff:08x}')
        result,log=savedit.apply(b,{'vehicles':[request(b)]})
        self.assertEqual(v.read(result)['records'][0]['inventoryLinks'][0]['repairCost'],0)
        self.assertFalse(v.read(result)['records'][0]['costResettable'])
        self.assertEqual(savedit.section(b,v.SEC),savedit.section(result,v.SEC))
        self.assertEqual(savedit.section(b,0x12345678),savedit.section(result,0x12345678))
        self.assertEqual(log[0]['to'],0)

    def test_unsupported(self):
        for kwargs in ({'cost':576059957},{'cost':0},{'duplicate':True},{'wrong_item':True},{'damaged':True},{'wrong_model':True}):
            with self.subTest(kwargs=kwargs):
                b=fixture(**kwargs)
                self.assertFalse(v.read(b)['records'][0]['costResettable'])
                with self.assertRaises(savedit.SaveError):
                    v.apply(b,[request(b)])

    def test_stale_and_exclusive(self):
        b=fixture()
        for old in (110,True,'610'):
            with self.assertRaisesRegex(savedit.SaveError,'stale_item'):
                v.apply(b,[request(b,old)])
        with self.assertRaisesRegex(savedit.SaveError,'bad_request'):
            v.apply(b,[dict(request(b),repairLights=True)])
