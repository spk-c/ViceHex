"""Preset planning, preview and same-format export regressions."""
import json
import struct
import unittest
from test_wardrobe import fixture as wardrobe_fixture
from test_weapon_custom import fixture as weapon_fixture, request as weapon_request
from test_vehicle_blocks import extended
from test_vehicle_editor import fixture as vehicle_fixture
from test_consumables import fixture as consumable_fixture
import test_consumables as tc
import offline_save as off
import save_presets as sp
import weapon_custom as wc
import savedit
import money


def with_master(b,version=15):
    """Add the same version section to the synthetic JSAV."""
    secs=off.validate_plain(b)
    rows=[(k,v[1]) for k,v in secs.items() if k!=sp.MASTER]
    rows.append((sp.MASTER,json.dumps({'version':version}).encode()))
    head=bytearray(b'JSAV'+struct.pack('<III',3,len(rows),0)+b'\0'*(20*len(rows)))
    for i,(k,data) in enumerate(rows):
        struct.pack_into('<IIIII',head,16+20*i,k,1,0,len(head),len(data));head+=data
    return bytes(head)+b'\0'*4


class PresetTests(unittest.TestCase):
    def check_export(self,target,donor,mode,character='lucia'):
        out,r=off.preset_transfer(target,donor,mode,character)
        self.assertIsNone(out)
        self.assertEqual(len(r['options']),1)
        opt=r['options'][0]
        self.assertTrue(opt['edits'])
        out,report=off.preset_transfer(target,donor,mode,character,opt['id'])
        self.assertTrue(report['verified'])
        self.assertEqual(report['selection'],opt)
        self.assertEqual(report['outputSha256'],off.sha(out))
        return out

    def test_weapon(self):
        target=weapon_fixture()
        donor,_=wc.apply(target,[weapon_request(target)])
        out=self.check_export(with_master(target),with_master(donor),'weapons')
        self.assertEqual(savedit.section(out,money.SEC_INV),savedit.section(donor,money.SEC_INV))

    def test_vehicle(self):
        target=with_master(vehicle_fixture([extended()]))
        donor=with_master(vehicle_fixture([extended(ident=77,plate=b'NEW 123 ')]))
        out=self.check_export(target,donor,'vehicles')
        r=sp.ve.read(out)['records'][0]
        self.assertEqual(r['id'],'00000003')
        self.assertEqual(r['plate'],'NEW 123')
        self.assertTrue(r['crcValid'])

    def test_inventory(self):
        target=consumable_fixture()
        donor,_=sp.consumables.apply(target,[tc.edit(next(r for r in tc.opts(target) if not r['missing']),4)])
        out=self.check_export(with_master(target),with_master(donor),'inventory')
        self.assertEqual(savedit.section(out,money.SEC_INV),savedit.section(donor,money.SEC_INV))

    def test_max_profile(self):
        target=consumable_fixture()
        p=dict(sp.DEFAULT_POLICY,health=False,armour=False,ammo=False,cash=False,checking=False)
        out=self.check_export(target,json.dumps(p).encode(),'max')
        self.assertEqual([r['value'] for r in tc.opts(out) if not r['missing']],[4])
        self.assertEqual(savedit.section(out,0x12345678),savedit.section(target,0x12345678))
        self.assertEqual(off.preset_transfer(out,json.dumps(p).encode(),'max','lucia')[1]['options'],[])

    def test_refusals(self):
        b=with_master(consumable_fixture())
        for raw in (b'{}',b'[]',json.dumps(dict(sp.DEFAULT_POLICY,ammo=1)).encode()):
            with self.assertRaises(ValueError):off.preset_transfer(b,raw,'max','lucia')
        with self.assertRaisesRegex(ValueError,'MasterVersion'):
            off.preset_transfer(b,with_master(consumable_fixture(),16),'inventory','lucia')
        with self.assertRaises(ValueError):off.preset_transfer(b,b,'inventory','lucia','bad')
        with self.assertRaises(ValueError):off.preset_transfer(b,b,'unknown','lucia')

    def test_http_and_asav(self):
        import base64
        import http.client
        from http.server import ThreadingHTTPServer
        import threading
        from unittest.mock import patch
        from test_offline_save import FakeCodec, asav
        import app
        b=consumable_fixture()
        raw=json.dumps(dict(sp.DEFAULT_POLICY,health=False,armour=False,ammo=False,cash=False,checking=False)).encode()
        expected,_=off.preset_transfer(b,raw,'max','lucia','max')
        class Codec(FakeCodec):
            def encrypt_save(self,plain,template,log):
                return template[:0x170]+plain,True
        for version in (1,2):
            wrapped=asav(b)
            if version==2:wrapped=wrapped[:4]+struct.pack('<I',2)+wrapped[8:]
            result,report=off.preset_transfer(wrapped,raw,'max','lucia','max',provider=Codec())
            self.assertTrue(report['verified'])
            self.assertEqual(off.decode(result,provider=Codec()),expected)
            self.assertTrue(off.same_template_identity(result,wrapped))
        body=struct.pack('<I',len(b))+b+raw
        server=ThreadingHTTPServer(('127.0.0.1',0),app.H)
        thread=threading.Thread(target=server.serve_forever,daemon=True,kwargs={'poll_interval':.02});thread.start()
        def req(op,extra=None):
            c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
            try:
                c.request('POST','/api/offline/presets/'+op,body,{'Content-Type':'application/octet-stream','X-ViceHex-Mode':'max','X-ViceHex-Character':'lucia',**(extra or {})})
                res=c.getresponse()
                return res.status,json.loads(res.read())
            finally:c.close()
        try:
            with patch.object(app,'OFFLINE_ONLY',True):
                status,result=req('list')
                self.assertEqual(status,200)
                self.assertNotIn('output',result)
                h={'X-ViceHex-Item':'max','X-ViceHex-Target-Sha':off.sha(b),'X-ViceHex-Donor-Sha':off.sha(raw)}
                self.assertEqual(req('import')[0],400)
                self.assertEqual(req('import',dict(h,**{'X-ViceHex-Donor-Sha':'0'*64}))[0],400)
                status,result=req('import',h)
                self.assertEqual(status,200)
                self.assertEqual(base64.b64decode(result['output']),expected)
            with patch.object(app,'OFFLINE_ONLY',False):
                self.assertNotEqual(req('list')[0],200)
        finally:
            server.shutdown();server.server_close();thread.join(3)
