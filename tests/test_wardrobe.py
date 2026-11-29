"""Synthetic tests for inactive outfit edits and explicit donor imports."""
import json
import struct
import unittest
from test_ammo_add import inv,cols,g,m
from test_appearance_editor import fixture as appearance_fixture
import wardrobe as w
import savedit
import offline_save

A,B,C=[m.joaat('garment_s01_tanktopcasual_fr1_'+x) for x in ('028_001','027_001','019_004')]

def fixture(donor=False,version=15,active=False,wrong_state=False,negative=False):
    a=w.a
    look=json.loads(savedit.section(appearance_fixture(),a.SEC))
    rows=look[a.PATH[0]][a.PATH[1]][a.PATH[2]]
    lucia=next(r for r in rows if a._hash(r['$key'])==f"0x{a.player.OUTFIT_KEY['lucia']:08x}")
    def kit(h,state='0x44e21c90'):
        return {a.KIT:{'$data':f'0x{h:08x}'},a.STATE:{'$data':state}}
    lucia[a.SAVED][1][a.KITS]=[kit(A)]
    lucia[a.SAVED][2][a.KITS]=[kit(B,'0x00000000' if wrong_state else '0x44e21c90')]
    if active:lucia[a.ACTIVE]={'$data':lucia[a.SAVED][1]['$key']}
    invs=[]
    for who,_,n in g.CHARACTERS:
        x=inv(who)
        main=x[m.K_MAIN];pos=len(main[g.G]['$data'])
        for key,val in ((g.G,30),(g.P,0),(g.I,m.joaat('wardrobe')),(g.S,0x3dabbfa7),(g.Q,1)):
            main[key]['$data'].append(val)
        main[g.F].append(False);x[m.K_ITEMS]['$data'].append((pos<<4)|1)
        garments=[A,B]+([C] if donor else []) if who=='lucia' else []
        if garments:x[m.K_PARENTS]['$data'].append(30)
        wardrobe_rows=[{g.G:40+i,g.P:2,g.I:h,g.S:0x025dd593,g.Q:1,g.F:False,w.WEAR:0} for i,h in enumerate(garments)]
        col=cols(w.COLUMNS,wardrobe_rows)
        for k,t in w.TYPES.items():col[k]['$content']=t
        x[w.WARD]=col
        x[m.K_ITEMS]['$data'].extend((i<<4)|4 for i in range(len(garments)))
        if negative:
            # Convert all registered GUIDs and parent values to signed identifiers.
            for L in g.LISTS:
                x[L][g.G]['$data']=[v-100000 for v in x[L][g.G]['$data']]
            x[m.K_PARENTS]['$data']=[v-100000 for v in x[m.K_PARENTS]['$data']]
        invs.append(x)
    invobj={w.c.PATH[0]:{w.c.PATH[1]:{w.c.PATH[2]:invs}}}
    sections={a.SEC:look,m.SEC_INV:invobj,w.MASTER:{'version':version},0x12345678:{'unrelated':True}}
    header=bytearray(b'JSAV'+struct.pack('<III',3,len(sections),0)+b'\0'*(20*len(sections)))
    for i,(h,obj) in enumerate(sections.items()):
        data=json.dumps(obj,separators=(',',':')).encode()
        struct.pack_into('<IIIII',header,16+20*i,h,1,0,len(header),len(data));header+=data
    return bytes(header)+b'\0'*4

def request(r):
    return {k:r[k] for k in ('character','outfit','kitIndex','kit','state')}|{'newKit':r['choices'][0]['id']}

class WardrobeTests(unittest.TestCase):
    def test_outfit_swap(self):
        b=fixture();rows=w.options(b)
        self.assertEqual(len(rows),2)
        r=next(x for x in rows if x['kit']==f'0x{A:08x}')
        out,log=savedit.apply(b,{'wardrobe':[request(r)]})
        self.assertEqual(len(log),1)
        for sec in (m.SEC_INV,w.MASTER,0x12345678):
            self.assertEqual(savedit.section(out,sec),savedit.section(b,sec))
        self.assertEqual(w.a.read(out)['characters'][0]['outfits'][1]['kits'][0]['kit'],f'0x{B:08x}')
        result,report=offline_save.edit(b,{'wardrobe':[request(r)]})
        self.assertTrue(report['verified'])
        self.assertEqual(result,out)

    def test_reject_active_and_unknown(self):
        self.assertFalse(any(r['kit']==f'0x{A:08x}' for r in w.options(fixture(active=True))))
        self.assertFalse(w.options(fixture(wrong_state=True)))
        b=fixture();r=w.options(b)[0]
        with self.assertRaisesRegex(savedit.SaveError,'read_only'):
            w.apply(b,[dict(request(r),newKit='0x12345678')])
        with self.assertRaisesRegex(savedit.SaveError,'stale_item'):
            w.apply(b,[dict(request(r),state='0x12345678')])
        with self.assertRaisesRegex(savedit.SaveError,'bad_request'):
            w.apply(b,[request(r),request(r)])

    def test_import_and_signed_guids(self):
        for negative in (False,True):
            b,d=fixture(negative=negative),fixture(donor=True,negative=negative)
            options=w.donor_options(b,d,'lucia')
            self.assertEqual([x['id'] for x in options],[f'{C:08x}'])
            out=w.import_one(b,d,'lucia',C)
            self.assertFalse(w.donor_options(out,d,'lucia'))
            for sec in (w.a.SEC,w.MASTER,0x12345678):
                self.assertEqual(savedit.section(out,sec),savedit.section(b,sec))
            _,invs,views=w.c._profiles(savedit.section(out,m.SEC_INV))
            self.assertIn(C,w._owned(invs[0],views[0],'lucia')[1])
            self.assertFalse(w.donor_options(b,d,'jason'))

    def test_import_refusals(self):
        b,d=fixture(),fixture(donor=True)
        with self.assertRaisesRegex(savedit.SaveError,'wardrobe_version'):
            w.import_one(b,fixture(donor=True,version=16),'lucia',C)
        with self.assertRaisesRegex(savedit.SaveError,'read_only'):
            w.import_one(b,d,'lucia',A)
        with self.assertRaisesRegex(savedit.SaveError,'read_only'):
            w.import_one(b,d,'jason',C)
