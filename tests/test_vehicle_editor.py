"""Synthetic CRC and vehicle-plate edit tests; no game save data."""
import json
from pathlib import Path
import struct
import sys
import unittest
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
import vehicle_editor as v
import savedit
import savebrowse
import offline_save


def record(ident=1, plate=b'ABC 123 ', extended=False, version=1):
    n=160 if not extended else 180
    raw=bytearray(n)
    struct.pack_into('<IIII',raw,0,n,0,10,1)
    struct.pack_into('<I',raw,20,v.money.joaat('ganado'))
    struct.pack_into('<III',raw,26,1,90,0)
    # A valid simple block needs a count and exactly that many uint32 words.
    # Use 92 bytes for the block, making the full record 162 bytes.
    if not extended:
        raw.extend(b'\0\0')
        n=len(raw)
        struct.pack_into('<I',raw,0,n)
        struct.pack_into('<III',raw,26,1,92,0)
        struct.pack_into('<I',raw,38,22)
    pos=n-20
    raw[pos-12:pos]=v.MARKER
    raw[pos:pos+8]=plate
    raw[pos+8:pos+12]=b'\xff'*4
    return {v.ID:ident,v.VERSION:version,v.CRC:zlib.crc32(raw),
            v.BYTES:{'$content':'char_array','$data':list(raw)}}


def fixture(rows=None):
    rows=[record(),record(2,b'XYZ 987 ')] if rows is None else rows
    txt=json.dumps({v.PATH[0]:{v.PATH[1]:{v.PATH[2]:rows}}},separators=(',',':')).encode()
    other=b'{"unrelated":true}'
    header=bytearray(b'JSAV'+struct.pack('<III',3,2,0)+b'\0'*40)
    struct.pack_into('<IIIII',header,16,v.SEC,1,0,len(header),len(txt))
    struct.pack_into('<IIIII',header,36,0x12345678,1,0,len(header)+len(txt),len(other))
    return bytes(header)+txt+other+b'\0'*4


def change(b, row=0, new='VICEHEX'):
    r=v.read(b)['records'][row]
    return {k:r[k] for k in ('row','id','crc')} | {'value':r['plate'],'newValue':new}


class VehicleEditorTests(unittest.TestCase):
    def test_roundtrip(self):
        b=fixture()
        r=v.read(b)['records']
        self.assertTrue(all(x['crcValid'] and x['editable'] for x in r))
        self.assertEqual(r[0]['model'],'ganado')
        result,log=savedit.apply(b,{'vehicles':[change(b)]})
        self.assertEqual(v.read(result)['records'][0]['plate'],'VICEHEX')
        self.assertEqual(v.read(result)['records'][1],r[1])
        self.assertEqual(savedit.section(result,0x12345678),savedit.section(b,0x12345678))
        old=v._records(savedit.section(b,v.SEC))[1][0]
        new=v._records(savedit.section(result,v.SEC))[1][0]
        a,c=v._payload(old),v._payload(new)
        self.assertEqual(a[:-20],c[:-20])
        self.assertEqual(a[-12:],c[-12:])
        self.assertEqual(new[v.CRC],zlib.crc32(c))
        self.assertEqual(log[0]['what'],'vehicle')
        restored,_=v.apply(result,[change(result,new='ABC 123')])
        self.assertEqual(savedit.section(restored,v.SEC),savedit.section(b,v.SEC))

    def test_noop(self):
        b=fixture()
        self.assertEqual(v.apply(b,[change(b,new='ABC 123')]),(b,[]))

    def test_multiple_records(self):
        b=fixture()
        result,_=v.apply(b,[change(b,0,'VICEHEX'),change(b,1,'SECOND')])
        self.assertEqual([r['plate'] for r in v.read(result)['records']],['VICEHEX','SECOND'])

    def test_extended_and_invalid_crc_readonly(self):
        bad=record(2);bad[v.CRC]^=1
        b=fixture([record(1,extended=True),bad,record(3,version=2)])
        self.assertEqual([r['editable'] for r in v.read(b)['records']],[False,False,False])
        for i in range(3):
            with self.assertRaisesRegex(savedit.SaveError,'read_only'):
                v.apply(b,[change(b,i)])

    def test_duplicate_id_readonly(self):
        b=fixture([record(1),record(1)])
        self.assertTrue(all(not r['editable'] for r in v.read(b)['records']))

    def test_bad_values_and_stale(self):
        b=fixture()
        for value in ('','123456789','1234','bad','A/B','   ',True,12):
            with self.subTest(value=value),self.assertRaises(savedit.SaveError):
                v.apply(b,[change(b,new=value)])
        c=change(b);c['crc']='00000000'
        with self.assertRaisesRegex(savedit.SaveError,'stale_item'):v.apply(b,[c])
        with self.assertRaisesRegex(savedit.SaveError,'bad_request'):v.apply(b,[change(b),change(b)])

    def test_raw_stays_locked(self):
        b=fixture()
        with self.assertRaisesRegex(savebrowse.BrowseError,'read_only'):
            savebrowse.apply(b,[{'section':'7e56d644','path':[],'value':0,'newValue':1}])

    def test_offline_export(self):
        b=fixture()
        out,report=offline_save.edit(b,{'vehicles':[change(b)]})
        self.assertTrue(report['verified'])
        self.assertTrue(report['changed'])
        self.assertEqual(v.read(out)['records'][0]['plate'],'VICEHEX')
