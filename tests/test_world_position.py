"""Synthetic tests for paired save-position edits."""
import json
import struct
import unittest
from test_vehicle_editor import v
import world_position as w
import savedit
import offline_save


def fixture(mismatch=False, wrong_char=False, carrying=False, flag=False):
    a={'$x':100.0,'$y':200.0,'$z':5.0}
    b={'$x':101.0 if not mismatch else 200.0,'$y':200.0,'$z':5.0}
    ident=w.player.OUTFIT_KEY['lucia']
    ped={w.PED_CHAR:ident,w.POS:a,'$0x2b1468f0':not flag,'unrelated':123}
    spawn={w.SPAWN_CHAR:ident if not wrong_char else w.player.OUTFIT_KEY['jason'],
           w.LAST:b,'$0x6bc7b5af':False,'unrelated':456}
    carry=[{w.fl.key('PropModelHash'):1 if carrying else 0,w.fl.key('AttachmentSlotHash'):0}]
    sections={
        w.world.PED:{w.PED_PATH[0]:{w.PED_PATH[1]:ped}},
        w.world.SPAWN:{w.SPAWN_PATH[0]:{w.SPAWN_PATH[1]:{w.SPAWN_PATH[2]:{w.SPAWN_PATH[3]:spawn,w.CARRY:carry}}}},
        w.world.SIMPLE:{w.world.CODE:{w.fl.key(w.world.SIMPLE):{}}},
        w.world.PERSIST:{w.world.CODE:{w.fl.key(w.world.PERSIST):{}}},
        w.FACTIONS:{w.fl.CODE:{w.fl.key(w.FACTIONS):{w.fl.key('Data'):{w.fl.key('EntityHeat'):[]}}}},
        w.LAW:{w.world.SCRIPT:{w.fl.key(w.LAW):{w.fl.key(0x45a134ec):{w.fl.key('HeatRequestSaveData'):[{w.fl.key('Key'):{'$data':'0x00000000'}}]}}}},
        0x12345678:{'unrelated':True}}
    header=bytearray(b'JSAV'+struct.pack('<III',3,len(sections),0)+b'\0'*(20*len(sections)))
    for i,(h,obj) in enumerate(sections.items()):
        data=json.dumps(obj,separators=(',',':')).encode()
        struct.pack_into('<IIIII',header,16+20*i,h,1,0,len(header),len(data));header+=data
    return bytes(header)+b'\0'*4


def request(b,target=None):
    p=w.read(b)['position']
    return {k:p[k] for k in ('character','ped','spawn')}|{'target':target or [500.0,600.0,7.0]}


class WorldPositionTests(unittest.TestCase):
    def test_roundtrip(self):
        b=fixture()
        out,log=savedit.apply(b,{'world':{'position':request(b)}})
        p=w.read(out)['position']
        self.assertEqual(p['spawn'],[500,600,7])
        self.assertEqual(p['ped'],[499,600,7])
        self.assertEqual(p['distance'],1)
        self.assertEqual(len(log),1)
        for sec in (w.FACTIONS,w.LAW,0x12345678):
            self.assertEqual(savedit.section(b,sec),savedit.section(out,sec))
        self.assertEqual(w.read(out)['heat'],{'factionEntries':0,'lawRequests':1,'lawNonzero':0})

    def test_unsupported(self):
        for flag in ('mismatch','wrong_char','carrying','flag'):
            b=fixture(**{flag:True})
            self.assertFalse(w.read(b)['position']['editable'])
            with self.assertRaisesRegex(savedit.SaveError,'read_only'):
                w.apply(b,request(b))

    def test_bad_values_and_stale(self):
        b=fixture()
        for target in ([True,2,3],[float('nan'),0,0],[20001,0,0],['1',2,3],[1,2]):
            with self.subTest(target=target),self.assertRaises(savedit.SaveError):
                w.apply(b,request(b,target))
        edit=request(b);edit['ped'][0]+=1
        with self.assertRaisesRegex(savedit.SaveError,'stale_item'):
            w.apply(b,edit)

    def test_noop_and_offline(self):
        b=fixture()
        self.assertEqual(w.apply(b,request(b,[101,200,5])),(b,[]))
        out,report=offline_save.edit(b,{'world':{'position':request(b)}})
        self.assertTrue(report['verified'])
        self.assertEqual(w.read(out)['position']['spawn'],[500,600,7])
