"""Synthetic tests for the observed block framing and experimental light reset."""
import struct
import unittest
import zlib

from test_vehicle_editor import fixture, change, v
import vehicle_blocks as vb
import savedit


def extended(ident=3, plate=b'ABC 123 ', states=None, malformed=None):
    if states is None:
        states=[('headlight_l',2.75),('headlight_r',4.0),('engine',75.0),('fueltank',20.0)]
    blocks={1:struct.pack('<II',1,v.money.joaat('rim_fixture')),
            2:bytes(16),3:bytes(4),4:bytes(4),5:struct.pack('<fII',1.0,0,0),
            6:bytes(12),7:plate,8:struct.pack('<I',len(states))+b''.join(
                struct.pack('<If',v.money.joaat(k),val) for k,val in states),9:bytes(4)}
    if malformed=='count': blocks[8]=struct.pack('<I',100)+blocks[8][4:]
    raw=bytearray(26)
    struct.pack_into('<IIII',raw,0,0,0,10,1)
    struct.pack_into('<I',raw,20,v.money.joaat('ganado'))
    for tag,data in blocks.items():
        raw+=struct.pack('<III',tag,len(data),int(tag in (3,4,5)))+data
    raw+=struct.pack('<III',0xffffffff,0,0)
    struct.pack_into('<I',raw,0,len(raw))
    return {v.ID:ident,v.VERSION:1,v.CRC:zlib.crc32(raw),
            v.BYTES:{'$content':'char_array','$data':list(raw)}}


class VehicleBlockTests(unittest.TestCase):
    def test_extended_plate(self):
        b=fixture([extended()])
        info=v.read(b)['records'][0]
        self.assertEqual(info['layout'],'extended')
        self.assertTrue(info['editable'])
        self.assertEqual(info['partCount'],1)
        result,_=v.apply(b,[change(b,new='VICEHEX')])
        self.assertEqual(v.read(result)['records'][0]['plate'],'VICEHEX')
        old=vb.parse(v._payload(extended()))
        new=vb.parse(v._payload(v._records(savedit.section(result,v.SEC))[1][0]))
        self.assertTrue(all(old[k]==new[k] for k in old if k!=7))

    def test_combined_reset_and_plate(self):
        b=fixture([extended()])
        c=change(b);c['repairLights']=True
        result,log=v.apply(b,[c])
        r=v.read(result)['records'][0]
        self.assertTrue(r['crcValid'])
        self.assertEqual(r['plate'],'VICEHEX')
        self.assertEqual(r['lightCandidates'],0)
        self.assertEqual({x['name']:x['value'] for x in r['states']},
                         {'headlight_l':4.0,'headlight_r':4.0,'engine':75.0,'fueltank':20.0})
        self.assertEqual(len(log),2)
        self.assertEqual(savedit.section(result,0x12345678),savedit.section(b,0x12345678))

    def test_repair_without_plate_change(self):
        b=fixture([extended(plate=b'BOB  RU\0')])
        r=v.read(b)['records'][0]
        self.assertFalse(r['editable'])
        self.assertTrue(r['repairable'])
        c=change(b,new=r['plate']);c['repairLights']=True
        result,_=v.apply(b,[c])
        self.assertEqual(v.read(result)['records'][0]['plate'],r['plate'])
        self.assertEqual(v.read(result)['records'][0]['lightCandidates'],0)

    def test_no_reference_or_out_of_range(self):
        for states in ([('headlight_l',2.0)],[('headlight_l',5.0),('headlight_r',4.0)],
                       [('headlight_l',-1.0),('headlight_r',4.0)]):
            b=fixture([extended(states=states)])
            self.assertFalse(v.read(b)['records'][0]['repairable'])
            with self.assertRaisesRegex(savedit.SaveError,'read_only'):
                v.apply(b,[dict(change(b),repairLights=True)])

    def test_malformed_and_duplicate(self):
        for r in (extended(malformed='count'),extended(states=[('headlight_l',4),('headlight_l',2)]),
                  extended(states=[('headlight_l',float('nan'))])):
            b=fixture([r])
            self.assertFalse(v.read(b)['records'][0]['editable'])
            self.assertFalse(v.read(b)['records'][0].get('repairable',False))
        b=fixture([extended(),extended()])
        self.assertTrue(all(not r['editable'] and not r['repairable'] for r in v.read(b)['records']))

    def test_repair_flag_must_be_boolean(self):
        b=fixture([extended()])
        with self.assertRaisesRegex(savedit.SaveError,'bad_request'):
            v.apply(b,[dict(change(b),repairLights=1)])

    def test_comparison(self):
        import sys
        from pathlib import Path
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
        from compare_vehicles import compare
        b=fixture([extended()])
        out,_=v.apply(b,[dict(change(b),repairLights=True)])
        report=compare(b,out)
        self.assertEqual(report['matched'],1)
        self.assertEqual([x['tag'] for x in report['changed'][0]['blocks']],[7,8])
        self.assertEqual(report['changed'][0]['states'][0]['name'],'headlight_l')
        self.assertEqual(report['changed'][0]['states'][0]['after'],4.0)
        self.assertEqual(compare(b,b)['changed'],[])

    def test_condition_reset(self):
        b=fixture([extended()])
        r=v.read(b)['records'][0]
        self.assertTrue(r['conditionResettable'])
        result,log=v.apply(b,[dict(change(b,new=r['plate']),resetCondition=True)])
        after=v.read(result)['records'][0]
        self.assertTrue(after['crcValid'])
        self.assertEqual(after['states'],[])
        self.assertFalse(after['conditionResettable'])
        before=vb.parse(v._payload(extended()))
        new=vb.parse(v._payload(v._records(savedit.section(result,v.SEC))[1][0]))
        self.assertEqual({tag:data for tag,(_,data) in new.items() if tag in vb.EMPTY_STATE},vb.EMPTY_STATE)
        self.assertTrue(all(before[tag][1]==new[tag][1] for tag in (1,5,6,7)))
        self.assertEqual(savedit.section(result,0x12345678),savedit.section(b,0x12345678))
        self.assertEqual(len(log),1)

    def test_normalized_reset_only(self):
        r=extended()
        raw=bytearray(v._payload(r))
        pos=vb.parse(raw)[5][0]
        struct.pack_into('<f',raw,pos,0.5)
        r[v.BYTES]['$data']=list(raw);r[v.CRC]=zlib.crc32(raw)
        b=fixture([r])
        info=v.read(b)['records'][0]
        self.assertTrue(info['normalizedResettable'])
        result,_=v.apply(b,[dict(change(b,new=info['plate']),resetNormalized=True)])
        new=v._payload(v._records(savedit.section(result,v.SEC))[1][0])
        self.assertEqual(new[:pos],raw[:pos])
        self.assertEqual(new[pos+4:],raw[pos+4:])
        self.assertEqual(struct.unpack_from('<f',new,pos)[0],1.0)
        self.assertFalse(v.read(result)['records'][0]['normalizedResettable'])

    def test_exclusive_and_unsupported(self):
        b=fixture([extended()])
        for flags in ({'resetCondition':True,'repairLights':True},{'resetNormalized':1}):
            with self.assertRaisesRegex(savedit.SaveError,'bad_request'):
                v.apply(b,[dict(change(b),**flags)])
        with self.assertRaisesRegex(savedit.SaveError,'read_only'):
            v.apply(b,[dict(change(b),resetNormalized=True)])
        simple=fixture()
        with self.assertRaisesRegex(savedit.SaveError,'read_only'):
            v.apply(simple,[dict(change(simple),resetCondition=True)])

    def test_appearance_presets(self):
        r=extended()
        raw=bytearray(v._payload(r))
        pos=vb.parse(raw)[6][0]
        raw[pos:pos+12]=bytes.fromhex('1f1e1d003dc77e94')+struct.pack('<f',0.5)
        r[v.BYTES]['$data']=list(raw);r[v.CRC]=zlib.crc32(raw)
        b=fixture([r])
        info=v.read(b)['records'][0]
        self.assertTrue(info['appearanceEditable'])
        self.assertEqual(info['appearanceCandidate'],'1f1e1d')
        self.assertEqual(len(info['componentHashes']),1)
        result,_=v.apply(b,[dict(change(b,new=info['plate']),appearancePreset='100c08')])
        new=v._payload(v._records(savedit.section(result,v.SEC))[1][0])
        self.assertEqual(new[:pos],raw[:pos])
        self.assertEqual(new[pos+3:],raw[pos+3:])
        self.assertEqual(new[pos:pos+3],bytes.fromhex('100c08'))
        self.assertEqual(v.read(result)['records'][0]['appearanceCandidate'],'100c08')
        self.assertEqual(savedit.section(result,0x12345678),savedit.section(b,0x12345678))
        for value in ('ffffff',123,True):
            with self.assertRaisesRegex(savedit.SaveError,'bad_value'):
                v.apply(b,[dict(change(b),appearancePreset=value)])
        with self.assertRaisesRegex(savedit.SaveError,'bad_request'):
            v.apply(b,[dict(change(b),appearancePreset='100c08',repairLights=True)])
        with self.assertRaisesRegex(savedit.SaveError,'read_only'):
            v.apply(fixture([extended()]),[dict(change(fixture([extended()])),appearancePreset='100c08')])

    def test_missing_inventory_links_are_not_invented(self):
        b=fixture([extended()])
        report=v.read(b)
        self.assertFalse(report['inventoryLinksAvailable'])
        self.assertEqual(report['records'][0]['inventoryLinks'],[])
