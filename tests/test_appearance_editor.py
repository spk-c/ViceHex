"""Synthetic tests for the character appearance editor."""
import json
import struct
import unittest
from test_vehicle_editor import v
import appearance_editor as a
import savedit
import offline_save


def fixture(dirt=23,sweat=0.75,duplicate=False,wrong_slot=False):
    key=a.fl.key
    def ref(h):return {'$data':h}
    def kit():return {a.KIT:ref('0x00000001'),a.STATE:ref('0x00000002')}
    chars=[]
    for who,_ in a.player.CHARACTERS:
        r={'$key':f'0x{a.player.OUTFIT_KEY[who]:08x}',
           a.SAVED:[{'$key':f'0x{i+1:08x}',a.KITS:[kit()] if i==0 else []} for i in range(31)],
           a.ACTIVE:ref('0x00000001' if not wrong_slot else '0xffffffff'),
           a.PREFERRED:ref('0x00000001'),
           a.CACHED:[{a.KIT:ref('0x00000001'),key('Category'):ref('0x00000002'),key('GarmentPreset'):ref('0x00000003')}],
           a.RPG:{key('DirtinessSkin'):dirt,key('Dirtiness'):100,key('SweatScale'):sweat,
                  **{key(k):0.5 for k in a.WETNESS},key('MakeupKit'):kit()},
           a.player.K_PARTS:[{'fixture':123}],a.player.K_CACHED:False}
        chars.append(r)
    txt=json.dumps({a.PATH[0]:{a.PATH[1]:{a.PATH[2]:chars}}},separators=(',',':')).encode()
    if duplicate:
        needle=f'"{key("Dirtiness")}":100'.encode()
        txt=txt.replace(needle,needle+b','+needle,1)
    other=b'{"unrelated":true}'
    header=bytearray(b'JSAV'+struct.pack('<III',3,2,0)+b'\0'*40)
    struct.pack_into('<IIIII',header,16,a.SEC,1,0,len(header),len(txt))
    struct.pack_into('<IIIII',header,36,0x12345678,1,0,len(header)+len(txt),len(other))
    return bytes(header)+txt+other+b'\0'*4


def request(b,who='lucia'):
    c=next(x for x in a.read(b)['characters'] if x['key']==who)
    return {'character':who,'clean':True,'values':{k:c['values'][k] for k in a.FIELDS}}


class AppearanceTests(unittest.TestCase):
    def test_roundtrip(self):
        b=fixture()
        before=a.read(b)
        out,log=savedit.apply(b,{'appearance':[request(b)]})
        after=a.read(out)
        self.assertEqual(len(log),3)
        self.assertEqual(after['characters'][1],before['characters'][1])
        c=after['characters'][0]
        self.assertFalse(c['cleanable'])
        self.assertTrue(all(c['values'][k]==0 for k in a.FIELDS))
        self.assertTrue(all(c['values'][k]==0.5 for k in a.WETNESS))
        for k in ('outfits','cachedKits','makeup','active','preferred'):
            self.assertEqual(c[k],before['characters'][0][k])
        self.assertEqual(savedit.section(b,0x12345678),savedit.section(out,0x12345678))
        old=savedit.section(b,a.SEC)
        expected=old
        for k in a.FIELDS:
            path=a.PATH+(0,a.RPG,a.fl.key(k))
            expected=a.je.put(expected,path,b'0.000000' if k=='SweatScale' else b'0')
        self.assertEqual(savedit.section(out,a.SEC),expected)

    def test_both_and_offline(self):
        b=fixture()
        out,report=offline_save.edit(b,{'appearance':[request(b),request(b,'jason')]})
        self.assertTrue(report['verified'])
        self.assertTrue(all(not c['cleanable'] for c in a.read(out)['characters']))

    def test_invalid_or_stale(self):
        b=fixture()
        for value in (True,999,'23'):
            c=request(b);c['values']['DirtinessSkin']=value
            with self.assertRaisesRegex(savedit.SaveError,'stale_item'):
                a.apply(b,[c])
        with self.assertRaisesRegex(savedit.SaveError,'bad_request'):
            a.apply(b,[request(b),request(b)])
        for kw in ({'dirt':2048},{'sweat':2.0}):
            x=fixture(**kw)
            self.assertFalse(a.read(x)['characters'][0]['cleanable'])
            with self.assertRaisesRegex(savedit.SaveError,'read_only'):
                a.apply(x,[request(x)])

    def test_invalid_layout(self):
        for kw in ({'duplicate':True},{'wrong_slot':True}):
            b=fixture(**kw)
            self.assertEqual(a.read(b)['characters'],[])
            with self.assertRaisesRegex(savedit.SaveError,'appearance_layout'):
                a.apply(b,[{'character':'lucia','clean':True,'values':{}}])
