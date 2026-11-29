"""Synthetic game-save tests for weapon kit variant editing."""
import json
import unittest
from test_ammo_add import inv,save,g,m
import weapon_custom as w
import savedit
import offline_save

MODEL=m.joaat('weaponspec_pistol_polymer_default')
KIT=m.joaat('weaponkit_pistol_polymer_001')
SLOT=0xd1a2baf4
BASE=m.joaat('weaponmod_pistol_polymer_mag_regular_01')
ALT=m.joaat('weaponmod_pistol_polymer_mag_plus_01')

def fixture(alternative=False,wrong_slot=False,ambiguous=False):
    x=inv('lucia')
    gun=x[g.K_WEAPONS];gun[g.I]['$data'][0]=MODEL
    parents=x[m.K_PARENTS]['$data'];parents.extend([13,30])
    main=x[m.K_MAIN]
    def add(guid,parent,item,slot,flag):
        i=len(main[g.G]['$data'])
        for k,v in ((g.G,guid),(g.P,parent),(g.I,item),(g.S,slot),(g.Q,1)):
            main[k]['$data'].append(v)
        main[g.F].append(flag);x[m.K_ITEMS]['$data'].append((i<<4)|1)
    add(30,2,KIT,m.joaat('slotid_weaponkit_pistol_polymer'),True)
    add(31,3,BASE,1 if wrong_slot else SLOT,True)
    if alternative:add(32,3,ALT,SLOT,ambiguous)
    txt=json.dumps({w.c.PATH[0]:{w.c.PATH[1]:{w.c.PATH[2]:[x,inv('jason')]}}},separators=(',',':')).encode()
    return save(txt)

def options(b):
    return [p['edit'] for gun in w.read(b)['weapons'] for p in gun['parts'] if p.get('edit') and p['edit']['choices']]

def request(b):
    e=options(b)[0]
    return {k:e[k] for k in ('inv','weaponGuid','kitGuid','guid','slot','value')}|{'newValue':f'{ALT:08x}'}

class WeaponCustomTests(unittest.TestCase):
    def test_replace(self):
        b=fixture()
        self.assertEqual(options(b)[0]['choices'][0]['mode'],'replace')
        out,log=savedit.apply(b,{'weaponCustom':[request(b)]})
        self.assertEqual(len(log),1)
        self.assertEqual(options(out)[0]['value'],f'{ALT:08x}')
        self.assertEqual(savedit.section(b,0x12345678),savedit.section(out,0x12345678))
        a=savedit.section(b,m.SEC_INV)
        expected=w.je.put(a,w.c.PATH+(0,m.K_MAIN,g.I,'$data',2),str(ALT).encode())
        self.assertEqual(savedit.section(out,m.SEC_INV),expected)
        result,report=offline_save.edit(b,{'weaponCustom':[request(b)]})
        self.assertTrue(report['verified']);self.assertEqual(result,out)

    def test_switch_existing(self):
        b=fixture(alternative=True)
        self.assertEqual(options(b)[0]['choices'][0]['mode'],'equip')
        out,_=w.apply(b,[request(b)])
        before=savedit.section(b,m.SEC_INV)
        expected=w.je.put(before,w.c.PATH+(0,m.K_MAIN,g.F,2),b'false')
        expected=w.je.put(expected,w.c.PATH+(0,m.K_MAIN,g.F,3),b'true')
        self.assertEqual(savedit.section(out,m.SEC_INV),expected)
        self.assertEqual(options(out)[0]['value'],f'{ALT:08x}')

    def test_refusals(self):
        self.assertFalse(options(fixture(wrong_slot=True)))
        self.assertFalse(options(fixture(alternative=True,ambiguous=True)))
        b=fixture();req=request(b)
        for change,error in (({'newValue':'ffffffff'},'read_only'),({'guid':'0'},'stale_item'),({'inv':True},'bad_request')):
            with self.assertRaisesRegex(savedit.SaveError,error):
                w.apply(b,[dict(req,**change)])
        with self.assertRaisesRegex(savedit.SaveError,'bad_request'):
            w.apply(b,[req,req])
