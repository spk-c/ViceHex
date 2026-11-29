"""Synthetic tests for the VIctory slot envelope; no private save fixtures."""
import struct
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
import offline_save as offline
import victory_save as victory
from test_editor_roundtrip import fixture
from test_offline_save import FakeCodec


def asav(version=2, slot="SARC0015"):
    plain = fixture()
    raw = bytearray(0x170 + len(plain))
    struct.pack_into("<4s7I", raw, 0, b"ASAV", version, 1, 3, 384, 0x170, len(raw), len(raw))
    raw[0x128:0x128+len(slot)] = slot.encode("ascii")
    struct.pack_into("<I", raw, 0x168, len(raw))
    raw[0x170:] = plain
    return bytes(raw)


def chives(raw, name=b"memory.dat"):
    return b"SLAYER1\0" + struct.pack("<II", 1, len(name)) + name + struct.pack("<Q", len(raw)) + raw


class VictoryTests(unittest.TestCase):
    def test_extract_chives(self):
        raw = asav(1)
        self.assertEqual(victory.extract_chives(chives(raw)), raw)
        for bad in (chives(raw)[:-1], chives(raw, b"../SARC0000"), chives(asav()), b"SLAYER1\0"):
            with self.assertRaises((ValueError, UnicodeError)):
                victory.extract_chives(bad)

    def test_slot_export_and_discovery(self):
        raw = asav()
        self.assertEqual(victory.slot_folder("SARC0015"), "SARC0015~f3ad35e1a05a7da0")
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "export"
            report = victory.export_slot(raw, root, provider=FakeCodec())
            self.assertTrue(report["verified"])
            path = Path(report["path"])
            self.assertEqual(len((path / "1").read_bytes()), 296)
            self.assertEqual(victory.read_slot(path), raw)
            self.assertEqual(len(victory.discover(root)), 1)
            with self.assertRaises(FileExistsError):
                victory.export_slot(raw, root, provider=FakeCodec())
            newer = path.parent / "v2"
            newer.mkdir()
            (newer / "0").write_bytes(raw)
            self.assertEqual(victory.discover(root)[0]["versionFolder"], "v1")
            (path / "manifest").write_bytes(b"bad")
            self.assertEqual(victory.discover(root), [])

    def test_reject_ps5_or_truncated_slot(self):
        with self.assertRaises(ValueError):
            victory.slot_files(asav(1))
        with self.assertRaises(ValueError):
            victory.slot_files(asav()[:-1])


    def test_archive_preserves_other_files_and_checks_paths(self):
        import io, zipfile
        raw = asav()
        prefix = victory.ZIP_PREFIX + victory.slot_folder("SARC0015") + "/v18/"
        entries = {prefix + k: v for k,v in victory.slot_files(raw).items()}
        entries[victory.ZIP_PREFIX + "Player~333dc56ddffd8ea0/v41/0"] = b"player"
        entries["storage/settings/settings.xml"] = b"settings"
        base = victory.archive_bytes(entries)
        self.assertEqual(victory.archive_slots(victory.archive_entries(base))["SARC0015"]["version"], 18)
        self.assertEqual(victory.archive_entries(victory.archive_replace(base, raw, provider=FakeCodec())), entries)
        with self.assertRaises(ValueError):
            victory.archive_replace(base, asav(slot="SARC0000"), provider=FakeCodec())
        for name in ("saves/../escape", "storage/CON", "saves/foo:bar", "storage/settings/settings.xml/child", "STORAGE/a"):
            buf = io.BytesIO()
            with zipfile.ZipFile(buf,"w") as z:
                for k,v in entries.items():
                    z.writestr(k,v)
                z.writestr(name,b"bad")
            with self.assertRaises(ValueError, msg=name):
                victory.archive_entries(buf.getvalue())

    def test_wrapped_title_backup_normalizes_and_omits_diagnostics(self):
        import io, zipfile
        raw = asav()
        prefix = victory.ZIP_PREFIX + victory.slot_folder("SARC0015") + "/v18/"
        entries = {prefix + k: v for k,v in victory.slot_files(raw).items()}
        entries["storage/settings/settings.xml"] = b"settings"
        def wrapped(extra):
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr("7952987A/", b"")
                for k, v in entries.items():
                    z.writestr("7952987A/" + k, v)
                for k, v in extra:
                    z.writestr(k, v)
            return buf.getvalue()
        base = wrapped([("7952987A/crashes.log", b"private"),
                        ("7952987A/temp/crash.dmp", b"dump"),
                        ("7952987A/temp/telemetry.json", b"telemetry")])
        self.assertEqual(victory.archive_entries(base), entries)
        self.assertEqual(victory.archive_slots(victory.archive_entries(base))["SARC0015"]["version"], 18)
        output = victory.archive_replace(base, raw, provider=FakeCodec())
        self.assertEqual(victory.archive_entries(output), entries)
        with zipfile.ZipFile(io.BytesIO(output)) as z:
            self.assertTrue(all(n.startswith(("saves/", "storage/")) for n in z.namelist()))
        for name in ("saves/other", "other/0", "7952987A/../escape",
                     "7952987A/temp/CON", "7952987A/temp/a:b",
                     "7952987A/" + prefix + "0", "7952987A/" + prefix + "0/child"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                victory.archive_entries(wrapped([(name, b"bad")]))

    def test_wrapped_backup_never_reads_ignored_payload(self):
        import io, zipfile
        from unittest.mock import patch
        raw = asav()
        prefix = "7952987A/" + victory.ZIP_PREFIX + victory.slot_folder("SARC0015") + "/v1/"
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            for k, v in victory.slot_files(raw).items():
                z.writestr(prefix + k, v)
            z.writestr("7952987A/temp/crash.dmp", b"diagnostic")
        real_read = zipfile.ZipFile.read
        def read(z, member, *args, **kwargs):
            if member.filename.startswith("7952987A/temp/"):
                raise AssertionError("ignored file was decompressed")
            return real_read(z, member, *args, **kwargs)
        with patch.object(zipfile.ZipFile, "read", read):
            self.assertIn("SARC0015", victory.archive_slots(victory.archive_entries(buf.getvalue())))

    def test_snapshot_and_http_backup(self):
        import app
        import http.client
        import threading
        import json
        from http.server import ThreadingHTTPServer
        from unittest.mock import patch
        raw = asav()
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            root = base / victory.SUFFIX
            slot = root / victory.slot_folder("SARC0015") / "v1"
            slot.mkdir(parents=True)
            for k,v in victory.slot_files(raw).items():
                (slot/k).write_bytes(v)
            settings = root / "SettingsProfileSettings~1234567890123456" / "v1"
            settings.mkdir(parents=True)
            (settings/"0").write_bytes(b"private settings")
            archive = victory.snapshot(root)
            self.assertFalse(any("SettingsProfileSettings" in n for n in victory.archive_entries(archive)))
            server = ThreadingHTTPServer(("127.0.0.1",0),app.H)
            thread = threading.Thread(target=server.serve_forever,daemon=True,kwargs={"poll_interval":.02})
            thread.start()
            def call(op,body=None,extra=None):
                c=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
                try:
                    c.request("GET" if body is None else "POST","/api/offline/victory/"+op,body=body,
                              headers={"Content-Type":"application/octet-stream",**(extra or {})})
                    r=c.getresponse()
                    return r.status,r.read()
                finally:
                    c.close()
            try:
                with patch.object(app,"OFFLINE_ONLY",True), patch.object(app,"DATA",base), patch.object(victory,"configured_root",return_value=root), patch.object(offline,"codec",return_value=FakeCodec()):
                    self.assertEqual(call("snapshot")[0],200)
                    self.assertEqual(json.loads(call("slots",archive)[1])["slots"][0]["slot"],"SARC0015")
                    self.assertEqual(call("extract",archive,{"X-ViceHex-Slot":"SARC0015"}),(200,raw))
                    self.assertEqual(call("extract",archive,{"X-ViceHex-Slot":"../bad"})[0],400)
                    pair=struct.pack("<I",len(archive))+archive+raw
                    status,out=call("replace",pair)
                    self.assertEqual(status,200)
                    self.assertEqual(victory.archive_entries(out),victory.archive_entries(archive))
                    backups=list((base/"victory-backups").glob("*.zip"))
                    self.assertEqual(len(backups),1)
                    self.assertEqual(backups[0].read_bytes(),archive)
                    self.assertEqual(call("replace",b"bad")[0],400)
                    self.assertEqual(call("slots",archive,{"Origin":"https://evil.example"})[0],403)
                with patch.object(app,"OFFLINE_ONLY",False):
                    self.assertEqual(call("snapshot")[0],404)
                self.assertEqual((slot/"0").read_bytes(),raw)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(3)


    def test_ps5_to_victory_preserves_profile(self):
        class TemplateCodec(FakeCodec):
            def encrypt_save(self, plain, raw, log):
                header=bytearray(raw[:0x170])
                struct.pack_into("<I",header,0x168,len(header)+len(plain))
                return bytes(header)+plain,True
        provider=TemplateCodec()
        xbox=asav()
        source=asav(1)
        prefix=victory.ZIP_PREFIX+victory.slot_folder("SARC0015")+"/v1/"
        entries={prefix+k:v for k,v in victory.slot_files(xbox).items()}
        entries["storage/settings/settings.xml"]=b"preserve"
        base=victory.archive_bytes(entries)
        for ps5 in (source,chives(source),fixture()):
            out,report=victory.ps5_to_victory(ps5,base,"SARC0015",provider=provider)
            self.assertTrue(report["verified"])
            self.assertFalse(report["inGameVerified"])
            self.assertEqual(report["targetVersion"],2)
            result=victory.archive_entries(out)
            self.assertEqual(result["storage/settings/settings.xml"],b"preserve")
            self.assertEqual(offline.decode(result[prefix+"0"],provider=provider),fixture())
        for invalid,slot in ((xbox,"SARC0015"),(source,"SARC0000"),(source,"../bad"),(b"invalid","SARC0015")):
            with self.assertRaises(ValueError):
                victory.ps5_to_victory(invalid,base,slot,provider=provider)
