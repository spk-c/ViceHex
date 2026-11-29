"""Wardrobe file transfer and appearance comparison regression tests."""
import base64
import http.client
from http.server import ThreadingHTTPServer
import json
import struct
import threading
import unittest
from unittest.mock import patch

from test_wardrobe import fixture, C, request
from test_offline_save import FakeCodec, asav
import offline_save as off
import wardrobe
import app


class WardrobeWebTests(unittest.TestCase):
    def test_formats(self):
        target,donor=fixture(),fixture(donor=True)
        for version in (0,1,2):
            class Codec(FakeCodec):
                def encrypt_save(self,plain,raw,log):
                    return raw[:0x170]+plain,True
            codec=Codec()
            raw=target if version==0 else asav(target)
            if version==2:raw=raw[:4]+struct.pack('<I',2)+raw[8:]
            out,preview=off.wardrobe_transfer(raw,donor,'lucia',provider=codec)
            self.assertIsNone(out)
            self.assertEqual(preview['options'][0]['id'],f'{C:08x}')
            out,report=off.wardrobe_transfer(raw,donor,'lucia',f'{C:08x}',provider=codec)
            self.assertTrue(report['verified'])
            self.assertEqual(off.kind(raw),off.kind(out))
            self.assertEqual(off.sha(out),report['outputSha256'])
            if version:self.assertTrue(off.same_template_identity(out,raw))
            self.assertEqual(off.decode(out,provider=codec),wardrobe.import_one(target,donor,'lucia',C))
        with self.assertRaises(ValueError):
            off.wardrobe_transfer(target,donor,'lucia','ffffffff')

    def test_appearance_comparison(self):
        b=fixture()
        out,_=wardrobe.apply(b,[request(wardrobe.options(b)[0])])
        r=off.compare_files(b,out,section='9653b39d')
        self.assertTrue(r['appearance']['supported'])
        lucia=r['appearance']['characters'][0]
        self.assertEqual(len(lucia['changedOutfits']),1)
        self.assertEqual(lucia['makeupBefore'],lucia['makeupAfter'])
        self.assertEqual(lucia['activeBefore'],lucia['activeAfter'])
        self.assertFalse(r['appearanceSections'][0]['identical'])

    def test_http_preview_and_import(self):
        target,donor=fixture(),fixture(donor=True)
        body=struct.pack('<I',len(target))+target+donor
        server=ThreadingHTTPServer(('127.0.0.1',0),app.H)
        thread=threading.Thread(target=server.serve_forever,daemon=True,kwargs={'poll_interval':.02})
        thread.start()
        def req(op,extra=None,data=body):
            c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
            try:
                c.request('POST','/api/offline/wardrobe/'+op,data,
                          {'Content-Type':'application/octet-stream','X-ViceHex-Character':'lucia',**(extra or {})})
                res=c.getresponse()
                return res.status,json.loads(res.read())
            finally:c.close()
        try:
            with patch.object(app,'OFFLINE_ONLY',True):
                status,result=req('list')
                self.assertEqual(status,200)
                self.assertNotIn('output',result)
                h={'X-ViceHex-Item':f'{C:08x}','X-ViceHex-Target-Sha':off.sha(target),'X-ViceHex-Donor-Sha':off.sha(donor)}
                self.assertEqual(req('import')[0],400)
                self.assertEqual(req('import',dict(h,**{'X-ViceHex-Donor-Sha':'0'*64}))[0],400)
                self.assertEqual(req('list',data=struct.pack('<I',0)+b'abc')[0],400)
                status,result=req('import',h)
                self.assertEqual(status,200)
                self.assertTrue(result['report']['verified'])
                self.assertEqual(base64.b64decode(result['output']),wardrobe.import_one(target,donor,'lucia',C))
            with patch.object(app,'OFFLINE_ONLY',False):
                self.assertNotEqual(req('list')[0],200)
        finally:
            server.shutdown();server.server_close();thread.join(3)
