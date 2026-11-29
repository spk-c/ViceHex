"""Synthetic game-shaped registered inventories for missing-ammo additions."""
import json
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
import ammo_add
import guns as g
import money as m
import savedit as s

PISTOL=m.joaat('weaponspec_pistol_civilian_default')
AMMO=m.joaat('ammo_pistol')
assert s._ITEMS.get(PISTOL,'').startswith('weaponspec_pistol_')


def cols(keys, rows):
    return {k: ([r.get(k,False) for r in rows] if k in g.BOOL_COLUMNS
                else {'$content':'uint32','$data':[r.get(k,0) for r in rows]})
            for k in keys}


def inv(who, has_ammo=False, has_weapon=True):
    root, container, gun, ammo = 11,12,13,14
    def row(guid,parent,item,slot,quantity=1):
        return {g.G:guid,g.P:parent,g.I:item,g.S:slot,g.Q:quantity,g.F:False}
    mains=[row(container,0,g.CONTAINER,g.CONTAINER_SLOT)]
    if has_ammo:
        mains.append(row(ammo,0,AMMO,g.AMMO_SLOT,10))
    weapons=[row(gun,1,PISTOL,g.OWNED_SLOT)] if has_weapon else []
    # The character row points to itself; the container and ammo point to it.
    roots=[row(root,0,g.ROOT_ITEM,g.ROOT_SLOT[who])]
    lists=[mains,[],weapons,[],roots]
    result={g.K_INV_ID:g.INVENTORY_ID[who],
            m.K_ITEMS:{'$content':'uint32','$data':[(i<<4)|li for li,rs in enumerate(lists,1) for i in range(len(rs))]},
            m.K_PARENTS:{'$content':'uint64','$data':[root,container] if has_weapon else [root]},
            g.K_HISTORY:[]}
    # Items and ParentGuids must follow main list (money's byte helpers).
    result={g.K_INV_ID:g.INVENTORY_ID[who],
            **{L:cols(g.WEAPON_COLUMNS if li==3 else g.MAIN_COLUMNS,rs)
               for li,(L,rs) in enumerate(zip(g.LISTS,lists),1)},
            m.K_ITEMS:result[m.K_ITEMS],m.K_PARENTS:result[m.K_PARENTS],g.K_HISTORY:[]}
    return result


def section(receiver_weapon=True, donor=True):
    return json.dumps({'$0x7a47cb05':{'$0xd3f59a5e':{g.K_INVS:[
        inv('lucia',False,receiver_weapon),inv('jason',donor)]}}},separators=(',',':')).encode()


def save(txt):
    other=b'{"untouched":true}'
    header=bytearray(b'JSAV'+struct.pack('<III',3,2,0)+b'\0'*40)
    struct.pack_into('<IIIII',header,16,m.SEC_INV,1,0,len(header),len(txt))
    struct.pack_into('<IIIII',header,36,0x12345678,1,0,len(header)+len(txt),len(other))
    return bytes(header)+txt+other+b'\0'*4


class AmmoAddTests(unittest.TestCase):
    def edit(self,amount=100):
        return {'inv':0,'idx':-AMMO,'value':0,'newValue':amount}

    def test_candidate(self):
        rows=s.ammo(section())
        self.assertEqual(len([r for r in rows if r.get('missing')]),1)
        self.assertEqual(next(r for r in rows if r.get('missing'))['max'],100)

    def test_roundtrip(self):
        original=save(section())
        updated,log=s.apply(original,{'ammo':[self.edit()]})
        rows=s.ammo(s.section(updated,m.SEC_INV))
        self.assertEqual([(r['inv'],r['value']) for r in rows],[(0,100),(1,10)])
        self.assertFalse(any(r.get('missing') for r in rows))
        self.assertEqual(s.section(original,0x12345678),s.section(updated,0x12345678))
        self.assertEqual(g._inventories(s.section(original,m.SEC_INV))[1][1],
                         g._inventories(s.section(updated,m.SEC_INV))[1][1])
        self.assertEqual(log[0]['to'],100)

    def test_no_donor_or_weapon(self):
        for txt in (section(False,True),section(True,False)):
            self.assertFalse(ammo_add.options(txt))
            with self.assertRaisesRegex(s.SaveError,'stale_item'):
                s.apply(save(txt),{'ammo':[self.edit()]})

    def test_invalid_registration_refused(self):
        root=json.loads(section())
        root['$0x7a47cb05']['$0xd3f59a5e'][g.K_INVS][1][m.K_ITEMS]['$data'].pop()
        txt=json.dumps(root,separators=(',',':')).encode()
        self.assertFalse(ammo_add.options(txt))

    def test_bounds_and_types(self):
        b=save(section())
        for value in (True,1.5,'100',-1,101):
            with self.subTest(value=value),self.assertRaises(s.SaveError):
                s.apply(b,{'ammo':[self.edit(value)]})

    def test_zero_skips_and_duplicate_refused(self):
        txt=section()
        self.assertEqual(s._apply_ammo(txt,[self.edit(0)]),(txt,[]))
        with self.assertRaisesRegex(s.SaveError,'bad_request'):
            s.apply(save(txt),{'ammo':[self.edit(),self.edit()]})

    def test_no_second_row(self):
        original=save(section())
        updated,_=s.apply(original,{'ammo':[self.edit()]})
        with self.assertRaisesRegex(s.SaveError,'stale_item'):
            s.apply(updated,{'ammo':[self.edit()]})
