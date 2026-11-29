"""Regression tests for the 1.38 deep audit (synthetic data only)."""
import os
import io
import zipfile
import shutil
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import sys
import http.client
from http.server import ThreadingHTTPServer
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "engine"), str(ROOT / "vendor")]
import app
import garlic
from poc import dt_local_saves as saves
import offline_save as offline
import money
import victory_save as victory
from test_editor_roundtrip import fixture, ammo_edit
from test_offline_save import FakeCodec, asav


class DeepAuditTests(unittest.TestCase):
    def test_equal_edited_archive_roundtrip(self):
        a = fixture()
        b, _ = offline.edit(a, {'ammo': [ammo_edit(value=20)]})
        with patch.object(app, 'OFFLINE_ONLY', True), patch.dict(app.STATE, {'session': None, 'slots': [], 'entryId': None}), patch.dict(app.OFFLINE_FILES, {}, clear=True), patch.dict(app.CACHE, {}, clear=True), patch.dict(app.JOB, {'status':'idle'}), patch.object(app.money, 'scan', return_value={'items':[], 'ledger':None}):
            app.offline_import_many([(a, 'a.jsav'), (b, 'b.jsav')])
            k1,k2 = [x['file'] for x in app.STATE['slots']]
            app.offline_patch_many([(k1, {'ammo':[ammo_edit(value=100)]}), (k2, {'ammo':[ammo_edit(value=100,old=20)]})])
            result = app.offline_archive()
            files = offline.archive_entries(result)
            self.assertEqual(len(files), 2)
            self.assertEqual(files[0][0], files[1][0])
            app.offline_remove(k1)
            app.offline_remove(k2)
            app.offline_import_archive(result)
            self.assertEqual(len(app.STATE['slots']), 2)
            self.assertEqual(len(offline.archive_entries(app.offline_archive(original=True))), 2)
            with self.assertRaisesRegex(ValueError, 'already'):
                app.offline_import(files[0][0], 'duplicate.jsav')

    def test_cleanup_keeps_job_busy_on_success_and_failure(self):
        for fail in (False, True):
            entered = threading.Event()
            release = threading.Event()
            def cleanup():
                entered.set()
                release.wait(5)
            def work():
                if fail:
                    raise app.Fail('test_error')
            with self.subTest(fail=fail), patch.dict(app.JOB, {'status':'idle','id':0}), patch.object(app,'kill_proc',side_effect=cleanup):
                try:
                    self.assertEqual(app.start_job('first',work),1)
                    self.assertTrue(entered.wait(2))
                    self.assertEqual(app.JOB['status'],'running')
                    with self.assertRaisesRegex(app.Fail,'busy'):
                        app.start_job('second',lambda:None)
                finally:
                    release.set()
                    for _ in range(200):
                        if app.JOB['status'] != 'running':
                            break
                        time.sleep(.01)
                self.assertEqual(app.JOB['status'], 'error' if fail else 'done')

    def test_unknown_trailing_bytes_are_not_discarded(self):
        a = fixture() + b'UNKNOWN-TAIL'
        self.assertTrue(offline.validate_plain(a))
        with self.assertRaisesRegex(money.SaveError,'unsupported_trailing_data'):
            offline.edit(a, {'ammo':[ammo_edit()]})
        b = fixture() + bytes(12)
        self.assertTrue(offline.edit(b, {'ammo':[ammo_edit()]})[1]['verified'])

    def test_metadata_write_failure_precedes_import(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source = root/'dec'/'slot'; source.mkdir(parents=True)
            (source/'save.jsav').write_bytes(fixture())
            encrypted = root/'encrypted'; encrypted.write_bytes(b'new encrypted')
            slot = {'file':'slot','dir':str(source),'inner':'save.jsav','account':'fixture','modified':False,'applied':None,'changes':[]}
            with patch.dict(app.STATE,{'session':str(root),'slots':[slot],'entryId':1,'readyToUpload':False}), patch.object(app.G,'encrypt',return_value=str(encrypted)), patch.object(app,'run_tool') as run, patch.object(app.os,'replace',side_effect=OSError('injected')):
                with self.assertRaisesRegex(OSError,'injected'):
                    app.job_patch('slot',{'ammo':[ammo_edit()]})
                run.assert_not_called()
                self.assertFalse(slot['modified'])
                self.assertFalse(app.STATE['readyToUpload'])
            with patch.dict(app.STATE,{'session':str(root),'slots':[slot],'entryId':1,'readyToUpload':False}), patch.object(app.G,'encrypt',return_value=str(encrypted)), patch.object(app,'run_tool') as run:
                app.job_patch('slot',{'ammo':[ammo_edit()]})
                run.assert_called_once()
                self.assertTrue(slot['modified'])
                self.assertTrue(app.STATE['readyToUpload'])
                self.assertTrue((root/'mod'/('slot.'+offline.sha(encrypted.read_bytes())+'.edits.json')).is_file())

    def test_default_root_without_windows_environment(self):
        with patch.dict(os.environ,{},clear=True), patch.object(Path,'home',return_value=Path('home')), patch('sys.platform','linux'):
            self.assertEqual(victory.default_root(),Path('home/.local/share/victory/data')/victory.SUFFIX)
        with patch.dict(os.environ,{'XDG_DATA_HOME':'custom'},clear=True), patch('sys.platform','linux'):
            self.assertEqual(victory.default_root(),Path('custom/victory/data')/victory.SUFFIX)
        with patch.dict(os.environ,{},clear=True), patch.object(Path,'home',return_value=Path('home')), patch('sys.platform','darwin'):
            self.assertEqual(victory.default_root(),Path('home/Library/Application Support/victory/data')/victory.SUFFIX)

    def test_identity_validation_in_all_asav_write_paths(self):
        class WrongSlot(FakeCodec):
            def encrypt_save(self,plain,raw,log):
                out=bytearray(raw[:0x170]+plain)
                out[0x128:0x130]=b'SARC0001'
                return bytes(out),True
        a=fixture()
        template=asav(a)
        edited,_=offline.edit(a,{'ammo':[ammo_edit()]})
        for operation in (lambda:offline.edit(template,{'ammo':[ammo_edit()]},provider=WrongSlot()),
                          lambda:offline.convert_to_template(edited,template,provider=WrongSlot()),
                          lambda:offline.repack(edited,template,provider=WrongSlot())):
            with self.assertRaisesRegex(ValueError,'round-trip'):
                operation()

    def test_cloud_zip_rejects_bad_layout_before_extraction(self):
        client = garlic.Garlic(proxy='')
        def archive(entries):
            buf = io.BytesIO()
            with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED) as z:
                for name, data in entries:
                    z.writestr(name,data)
            return buf.getvalue()
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for entries in ([('slot/../escape',b'bad')], [('slot/file',b'a'),('Slot/File',b'b')],
                            [('slot/file',b'a'),('slot/file/child',b'b')],
                            [('slot/file',b'a'),('other/file',b'b')], [('slot/CON',b'a')]):
                with self.subTest(entries=entries), patch.object(client,'_submit',return_value='job'), patch.object(client,'_wait'), patch.object(client,'_result',side_effect=lambda jid,p:Path(p).write_bytes(archive(entries))):
                    with self.assertRaises(garlic.GarlicError):
                        client.decrypt('fixture',root)
                    self.assertEqual(list(root.iterdir()),[])
            good=archive([('slot/save',b'good')])
            with patch.object(client,'_submit',return_value='job'), patch.object(client,'_wait'), patch.object(client,'_result',side_effect=lambda jid,p:Path(p).write_bytes(good)):
                with patch.object(garlic,'MAX_RESULT_BYTES',2):
                    with self.assertRaisesRegex(garlic.GarlicError,'size limit'):
                        client.decrypt('fixture',root)
                target=Path(client.decrypt('fixture',root))
                self.assertEqual((target/'save').read_bytes(),b'good')
                with self.assertRaisesRegex(garlic.GarlicError,'already exists'):
                    client.decrypt('fixture',root)
                self.assertEqual((target/'save').read_bytes(),b'good')

    def test_cloud_image_failure_preserves_previous(self):
        client = garlic.Garlic(proxy='')
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);target=root/'image'
            target.write_bytes(b'old')
            def deliver(jid,p):
                with zipfile.ZipFile(p,'w') as z:
                    z.writestr('image',b'x'*4096)
            with patch.object(client,'_result',side_effect=deliver):
                with patch.object(garlic.os,'replace',side_effect=OSError('injected')):
                    with self.assertRaisesRegex(OSError,'injected'):
                        client._image_result('job',str(target))
                    self.assertEqual(target.read_bytes(),b'old')
                self.assertEqual(client._image_result('job',str(target)),str(target))
                self.assertEqual(target.read_bytes(),b'x'*4096)

    def test_recovery_cleanup_retires_marker_before_payload_deletion(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            target=root/'target';target.write_bytes(b'old')
            source=root/'source';source.write_bytes(b'new')
            index=root/'index';index.write_bytes(b'index')
            entry=root/'entry';entry.write_bytes(b'entry')
            real_remove=shutil.rmtree
            def interrupted(path,*args,**kwargs):
                if Path(path).name.startswith('.vicehex-import-'):
                    self.assertFalse((Path(path)/'pending.json').exists())
                    (Path(path)/'previous').unlink()
                    raise KeyboardInterrupt()
                return real_remove(path,*args,**kwargs)
            with patch.object(saves,'selected_file',return_value=(1,{}, {},target)), patch.object(saves,'root_manifest',return_value=index), patch.object(saves,'entry_manifest',return_value=entry), patch.object(saves,'load_manifest',return_value=(1,{})), patch.object(saves,'persist_manifest_entry'), patch.object(saves,'public_entry',return_value={}), patch.object(saves.shutil,'rmtree',side_effect=interrupted):
                with self.assertRaises(KeyboardInterrupt):
                    saves.import_save(root,1,'target',source)
            self.assertEqual(target.read_bytes(),b'new')
            self.assertFalse(saves.pending_imports(root))

    def test_expensive_offline_requests_refuse_concurrency(self):
        server=ThreadingHTTPServer(('127.0.0.1',0),app.H)
        thread=threading.Thread(target=server.serve_forever,daemon=True,kwargs={'poll_interval':.02})
        thread.start()
        def request(path,body=None):
            c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
            try:
                c.request('GET' if body is None else 'POST',path,body=body,
                          headers={'Content-Type':'application/octet-stream'})
                response=c.getresponse()
                response.read()
                return response.status
            finally:
                c.close()
        try:
            with patch.object(app,'OFFLINE_ONLY',True):
                self.assertTrue(app.OFFLINE_REQUESTS.acquire(blocking=False))
                try:
                    self.assertEqual(request('/api/offline/inspect',fixture()),503)
                    self.assertEqual(request('/api/offline/archive'),503)
                    self.assertEqual(request('/api/state'),200)
                finally:
                    app.OFFLINE_REQUESTS.release()
                self.assertEqual(request('/api/offline/inspect',fixture()),200)
                self.assertEqual(request('/api/offline/inspect',b'bad'),400)
                self.assertEqual(request('/api/offline/inspect',fixture()),200)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(3)
