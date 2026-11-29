"""Offline file workflow tests; no console, cloud or third-party code."""
import base64
import io
import zipfile
import http.client
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from http.server import ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "engine"), str(ROOT / "vendor")]
import app
import offline_save as offline
import jsonedit
from test_editor_roundtrip import fixture, ammo_edit


def asav(plain):
    return b"ASAV" + struct.pack("<III", 1, 1, 3) + bytes(0x160) + plain


def backup_zip(files, mutate=None, extra=None, compression=zipfile.ZIP_STORED):
    rows = [{"file": "%02d.jsav" % (i+1), "originalName": "save%d.jsav" % i,
             "format": "JSAV", "sha256": offline.sha(raw), "originalSha256": offline.sha(raw)}
            for i, raw in enumerate(files)]
    manifest = {"originals": True, "files": rows}
    if mutate:
        mutate(manifest)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=compression) as z:
        for i, raw in enumerate(files):
            z.writestr("%02d.jsav" % (i+1), raw)
        z.writestr("manifest.json", json.dumps(manifest))
        if extra:
            z.writestr(extra, b"unexpected")
    return out.getvalue()


class FakeCodec:
    def decrypt_save(self, raw, log):
        return raw[0x170:], None, {"ok": True, "index_bad": False}
    def encrypt_save(self, plain, raw, log):
        return asav(plain), True


class OfflineTests(unittest.TestCase):
    def test_jsav_edit(self):
        original = fixture()
        out, report = offline.edit(original, {"ammo": [ammo_edit()]})
        self.assertNotEqual(original, out)
        self.assertEqual(report["originalSha256"], offline.sha(original))
        self.assertEqual(report["outputSha256"], offline.sha(out))
        self.assertEqual(offline.inspect(out)["ammo"][0]["value"], 100)
        self.assertEqual(offline.inspect(original)["ammo"][0]["value"], 5)

    def test_asav_roundtrip(self):
        original = asav(fixture())
        out, report = offline.edit(original, {"ammo": [ammo_edit()]}, provider=FakeCodec())
        self.assertTrue(report["verified"])
        self.assertEqual(offline.decode(out, provider=FakeCodec()), offline.edit(fixture(), {"ammo": [ammo_edit()]})[0])
        plain, _ = offline.edit(original, {}, output_format="JSAV", provider=FakeCodec())
        self.assertEqual(plain, fixture())
        same, report = offline.edit(original, {}, provider=FakeCodec())
        self.assertEqual(same, original)
        self.assertFalse(report["changed"])

    def test_asav_v2_and_template_conversion(self):
        class VersionCodec(FakeCodec):
            def encrypt_save(self, plain, raw, log):
                return raw[:0x170] + plain, True
        c = VersionCodec()
        v1 = asav(fixture())
        v2 = v1[:4] + struct.pack("<I", 2) + v1[8:]
        self.assertEqual(offline.kind(v2), "ASAV")
        self.assertEqual(offline.asav_header(v2)["platform"], "Xbox/VIctory")
        self.assertEqual(offline.decode(v2, provider=c), fixture())
        out, report = offline.edit(v2, {"ammo": [ammo_edit()]}, provider=c)
        self.assertTrue(report["verified"])
        self.assertEqual(offline.asav_header(out)["version"], 2)
        converted, report = offline.convert_to_template(out, v1, provider=c)
        self.assertTrue(report["verified"])
        self.assertEqual(offline.asav_header(converted)["version"], 1)
        self.assertEqual(offline.decode(converted, provider=c), offline.decode(out, provider=c))
        summary = offline.compare(out, converted, provider=c)
        self.assertTrue(summary["sameDecodedData"])
        self.assertEqual(summary["sharedSections"], summary["sourceSections"])
        with self.assertRaisesRegex(ValueError, "round-trip"):
            offline.edit(v2, {"ammo": [ammo_edit()]}, provider=FakeCodec())
        with self.assertRaises(ValueError):
            offline.kind(v2[:4] + struct.pack("<I", 3) + v2[8:])

    def test_asav_reject_bad_roundtrip(self):
        c = FakeCodec()
        c.encrypt_save = lambda plain, raw, log: (raw, True)
        with self.assertRaisesRegex(ValueError, "round-trip"):
            offline.edit(asav(fixture()), {"ammo": [ammo_edit()]}, provider=c)
        c.decrypt_save = lambda raw, log: (fixture(), None, {"ok": False})
        with self.assertRaisesRegex(ValueError, "integrity"):
            offline.decode(asav(fixture()), provider=c)

    def test_reject_invalid(self):
        for bad in (b"", b"ASAV", b"JSAV", b"PK" * 50):
            with self.subTest(bad=bad[:4]), self.assertRaises((ValueError, struct.error)):
                offline.inspect(bad)
        self.assertFalse(offline.inspect(b'{"CodeSaveBlocks":[]}')["editable"])
        with self.assertRaises(ValueError):
            offline.edit(b'{"CodeSaveBlocks":[]}', {})
        with self.assertRaises(ValueError):
            offline.edit(fixture(), {"unknown": 1})
        with self.assertRaises(ValueError):
            offline.edit(fixture(), {}, output_format="ASAV")

    def test_json_string_scanner(self):
        raw = json.dumps({"a": 'escaped " quote', "b": [1, 2]}, separators=(",", ":")).encode()
        self.assertEqual(json.loads(jsonedit.get(raw, ["a"])), 'escaped " quote')
        self.assertEqual(jsonedit.get(raw, ["b", 1]), b"2")
        # A long unterminated string cannot induce regex backtracking.
        invalid = bytes([34]) + bytes([92, 92, 92, 34]) * 50000
        with self.assertRaises(jsonedit.PathError):
            jsonedit.skip(invalid, 0)
        with self.assertRaises(jsonedit.PathError):
            list(jsonedit._children(b'{"a" 1}', 0))

    def test_repack_matching_template(self):
        original = fixture()
        template = asav(original)
        provider = FakeCodec()
        unchanged, report = offline.repack(original, template, provider=provider)
        self.assertEqual(unchanged, template)
        self.assertFalse(report["changed"])
        edited, _ = offline.edit(original, {"ammo": [ammo_edit()]})
        packed, report = offline.repack(edited, template, provider=provider)
        self.assertTrue(report["verified"])
        self.assertEqual(offline.decode(packed, provider=provider), edited)
        with self.assertRaises(ValueError):
            offline.repack(edited, original, provider=provider)
        provider.encrypt_save = lambda plain, raw, log: (raw, True)
        with self.assertRaisesRegex(ValueError, "round-trip"):
            offline.repack(edited, template, provider=provider)

    def test_verified_publication_failure(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            target = root / "new.jsav"
            out = fixture()
            with self.assertRaisesRegex(ValueError, "verification"):
                offline.write_verified(target, out, {"outputSha256": "wrong"})
            self.assertFalse(target.exists())
            self.assertEqual(list(root.iterdir()), [])
            with patch.object(offline.os, "link", side_effect=OSError("unsupported filesystem")):
                with self.assertRaises(OSError):
                    offline.write_verified(target, out, {"outputSha256": offline.sha(out)})
            self.assertEqual(list(root.iterdir()), [])
            offline.write_verified(target, out, {"outputSha256": offline.sha(out)})
            self.assertEqual(target.read_bytes(), out)
            with self.assertRaises(FileExistsError):
                offline.write_verified(target, b"other", {"outputSha256": offline.sha(b"other")})
            self.assertEqual(target.read_bytes(), out)

    def test_probe_read_only(self):
        self.assertEqual(offline.probe(fixture())["format"], "JSAV")
        self.assertEqual(offline.probe(asav(fixture()))["format"], "ASAV")
        self.assertEqual(offline.probe(b'{"a":1}')["format"], "JSON")
        self.assertEqual(offline.probe(bytes.fromhex("0200000000000000") + bytes(1024*1024-8))["format"], "opaque-v2-candidate")
        self.assertFalse(offline.probe(b"unknown")["editable"])
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as archive:
            archive.writestr("../never-extracted", b"test")
        report = offline.probe(buf.getvalue())
        self.assertEqual(report["format"], "ZIP")
        self.assertEqual(report["members"], 1)
        self.assertEqual(report["uncompressedBytes"], 4)
        self.assertFalse(report["editable"])

    def test_read_only_compare(self):
        original = fixture()
        changed, _ = offline.edit(original, {"ammo": [ammo_edit()]})
        report = offline.compare_files(original, changed)
        self.assertEqual(report["inputFormats"], ["JSAV", "JSAV"])
        self.assertEqual(report["inputSha256"], [offline.sha(original), offline.sha(changed)])
        self.assertTrue(report["changedSections"])
        self.assertIsNone(report["scriptLaw"]["identical"])
        self.assertEqual(offline.compare_files(original, original)["changedSections"], [])
        self.assertEqual(offline.compare_files(original, changed, section="138c815f")["changedSections"], [])
        self.assertTrue(offline.compare_files(asav(original), changed, provider=FakeCodec())["changedSections"])
        with self.assertRaises(ValueError):
            offline.compare_files(original, changed, section="invalid")
        with self.assertRaises(ValueError):
            offline.compare_files(original, b"not a save")

    def test_archive_parser_refuses_untrusted_members(self):
        raw = fixture()
        second, _ = offline.edit(raw, {"ammo":[ammo_edit()]})
        self.assertEqual(offline.archive_entries(backup_zip([raw, second])),
                         [(raw, "save0.jsav"), (second, "save1.jsav")])
        bad = [
            backup_zip([raw], mutate=lambda m: m["files"][0].update(sha256="0"*64, originalSha256="0"*64)),
            backup_zip([raw], mutate=lambda m: m["files"][0].update(file="../01.jsav")),
            backup_zip([raw], mutate=lambda m: m["files"][0].update(originalSha256="0"*64)),
            backup_zip([raw], extra="../escape"),
            backup_zip([raw], compression=zipfile.ZIP_DEFLATED),
            backup_zip([raw, raw]),
            backup_zip([raw], mutate=lambda m: m.update(files=[])),
        ]
        for data in bad:
            with self.subTest(length=len(data)), self.assertRaises(ValueError):
                offline.archive_entries(data)

    def test_codec_pin(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "not_codec.py"
            p.write_text("raise AssertionError('must never execute')")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                offline.codec(p)
        with patch.dict(os.environ, {offline.CODEC_ENV: ""}):
            with self.assertRaisesRegex(ValueError, "separately supplied"):
                offline.decode(asav(fixture()))

    def test_copy_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "a", Path(d) / "b"
            a.write_bytes(fixture())
            offline.write_copy(a, b, {"ammo":[ammo_edit()]})
            self.assertEqual(a.read_bytes(), fixture())
            with self.assertRaises(FileExistsError):
                offline.write_copy(a, b, {})
            with self.assertRaises(FileExistsError):
                offline.write_copy(a, a, {})


class OfflineHttpTests(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), app.H)
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": .02}, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.thread.join, 3)
        self.addCleanup(self.server.shutdown)

    def request(self, path, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        try:
            conn.request("GET" if body is None else "POST", path, body=body,
                         headers={"Content-Type": "application/octet-stream", **(headers or {})})
            r = conn.getresponse()
            return r.status, r.read()
        finally:
            conn.close()

    def test_offline_assets(self):
        for path in ("/offline.html", "/offline.css", "/offline.js"):
            self.assertEqual(self.request(path)[0], 200)

    def test_inspect_and_edit_without_signin(self):
        with patch.object(app.G, "key", None), patch.object(app, "start_job") as job:
            code, data = self.request("/api/offline/inspect", fixture())
            self.assertEqual(code, 200)
            self.assertEqual(json.loads(data)["format"], "JSAV")
            meta = json.dumps({"edits": {"ammo": [ammo_edit()]}, "format": "JSAV"}).encode()
            code, data = self.request("/api/offline/edit", struct.pack("<I", len(meta)) + meta + fixture())
            self.assertEqual(code, 200, data)
            output = json.loads(data)
            self.assertEqual(offline.inspect(base64.b64decode(output["output"]))["ammo"][0]["value"], 100)
            job.assert_not_called()

    def test_offline_only_refuses_console(self):
        with patch.object(app, "OFFLINE_ONLY", True), patch.object(app, "start_job") as job:
            code, content = self.request("/")
            self.assertEqual(code, 200)
            self.assertIn(b"app.js", content)
            self.assertEqual(self.request("/api/state")[0], 200)
            self.assertEqual(self.request("/api/discover", b"{}")[0], 403)
            self.assertEqual(self.request("/api/offline/inspect", fixture())[0], 200)
            self.assertTrue(json.loads(self.request("/api/offline/status")[1])["offlineOnly"])
            job.assert_not_called()

    def test_visual_editor_roundtrip(self):
        with patch.object(app, "OFFLINE_ONLY", True), patch.dict(app.STATE, {"session": None, "slots": [], "entryId": None}), patch.dict(app.OFFLINE_FILES, {}, clear=True), patch.dict(app.CACHE, {}, clear=True), patch.dict(app.JOB, {"status": "idle"}), patch.object(app.money, "scan", return_value={"items": [], "ledger": None}):
            code, data = self.request("/api/offline/import", fixture(), {"X-ViceHex-Name": "test.jsav"})
            self.assertEqual(code, 200, data)
            st = json.loads(data)
            slot = st["slots"][0]["file"]
            self.assertIsNone(st["garlic"])
            self.assertEqual(st["slots"][0]["format"], "JSAV")
            self.assertEqual(self.request("/api/slot?file=" + slot)[0], 200)
            self.assertEqual(self.request("/api/stats?file=" + slot)[0], 200)
            self.assertEqual(self.request("/api/savedata?file=" + slot)[0], 200)
            body = json.dumps({"slot": slot, "ammo": [ammo_edit()]}).encode()
            self.assertEqual(self.request("/api/patch", body)[0], 200)
            def wait_job():
                for _ in range(100):
                    st = json.loads(self.request("/api/state")[1])
                    if st["job"]["status"] != "running":
                        self.assertEqual(st["job"]["status"], "done", st["job"])
                        return st
                    time.sleep(.02)
                self.fail("job did not finish")
            st = wait_job()
            self.assertTrue(st["slots"][0]["modified"])
            url = "/api/offline/export?file=" + slot
            self.assertEqual(self.request(url + "&original=1")[1], fixture())
            self.assertEqual(offline.inspect(self.request(url)[1])["ammo"][0]["value"], 100)
            self.assertEqual(self.request("/api/upload", b"{}")[0], 403)
            self.assertEqual(self.request("/api/restore", b"{}")[0], 200)
            self.assertFalse(wait_job()["slots"][0]["modified"])
            self.assertEqual(self.request(url)[1], fixture())

    def test_multi_save_atomic_batch_archive_and_remove(self):
        with patch.object(app, "OFFLINE_ONLY", True), patch.dict(app.STATE, {"session": None, "slots": [], "entryId": None}), patch.dict(app.OFFLINE_FILES, {}, clear=True), patch.dict(app.CACHE, {}, clear=True), patch.dict(app.JOB, {"status": "idle"}), patch.object(app.money, "scan", return_value={"items": [], "ledger": None}):
            a = fixture()
            second_edit = dict(ammo_edit(), newValue=20)
            b, _ = offline.edit(a, {"ammo": [second_edit]})
            for raw in (a, b):
                code, result = self.request("/api/offline/import", raw, {"X-ViceHex-Name": "same.jsav"})
                self.assertEqual(code, 200, result)
            slots = json.loads(result)["slots"]
            first, second = [x["file"] for x in slots]
            self.assertEqual(len(slots), 2)
            self.assertEqual(self.request("/api/offline/import", a)[0], 400)
            def post(path, obj):
                code, result = self.request(path, json.dumps(obj).encode())
                self.assertEqual(code, 200, result)
            def wait_job(expected):
                for _ in range(100):
                    st = json.loads(self.request("/api/state")[1])
                    if st["job"]["status"] != "running":
                        self.assertEqual(st["job"]["status"], expected, st["job"])
                        return st
                    time.sleep(.02)
                self.fail("job did not finish")
            post("/api/patch-many", {"items":[{"slot":first, "ammo":[ammo_edit()]}, {"slot":second, "ammo":[dict(ammo_edit(), value=999)]}]})
            st = wait_job("error")
            self.assertFalse(any(x["modified"] for x in st["slots"]))
            post("/api/patch-many", {"items":[{"slot":first, "ammo":[ammo_edit()]}, {"slot":second, "ammo":[dict(ammo_edit(), value=20, newValue=42)]}]})
            st = wait_job("done")
            self.assertTrue(all(x["modified"] for x in st["slots"]))
            for originals in (False, True):
                code, content = self.request("/api/offline/archive" + ("?original=1" if originals else ""))
                self.assertEqual(code, 200)
                with zipfile.ZipFile(io.BytesIO(content)) as archive:
                    report = json.loads(archive.read("manifest.json"))
                    self.assertEqual(len(report["files"]), 2)
                    for i, item in enumerate(report["files"]):
                        data = archive.read(item["file"])
                        self.assertEqual(offline.sha(data), item["sha256"])
                        if originals:
                            self.assertEqual(data, (a, b)[i])
                        else:
                            self.assertEqual(offline.inspect(data)["ammo"][0]["value"], (100, 42)[i])
            post("/api/restore", {"file":first})
            st = wait_job("done")
            self.assertFalse(st["slots"][0]["modified"])
            self.assertTrue(st["slots"][1]["modified"])
            post("/api/offline/remove", {"file":first})
            self.assertEqual(self.request("/api/offline/export?file=" + first)[0], 404)
            self.assertEqual(len(json.loads(self.request("/api/state")[1])["slots"]), 1)

    def test_archive_import_is_atomic_and_roundtrips(self):
        with patch.object(app, "OFFLINE_ONLY", True), patch.dict(app.STATE, {"session": None, "slots": [], "entryId": None}), patch.dict(app.OFFLINE_FILES, {}, clear=True), patch.dict(app.CACHE, {}, clear=True), patch.dict(app.JOB, {"status": "idle"}), patch.object(app.money, "scan", return_value={"items": [], "ledger": None}):
            a = fixture()
            b, _ = offline.edit(a, {"ammo":[ammo_edit()]})
            url = "/api/offline/import-archive"
            invalid_jsav = b"JSAV" + bytes(12)
            self.assertEqual(self.request(url, backup_zip([a, invalid_jsav]))[0], 400)
            self.assertEqual(len(app.STATE["slots"]), 0)
            self.assertEqual(self.request(url, backup_zip([a, b]), {"Origin":"https://evil.example"})[0], 403)
            code, result = self.request(url, backup_zip([a,b]))
            self.assertEqual(code, 200, result)
            slots = json.loads(result)["slots"]
            self.assertEqual(len(slots), 2)
            self.assertEqual(self.request(url, backup_zip([a,b]))[0], 400)
            self.assertEqual(len(app.STATE["slots"]), 2)
            code, archive = self.request("/api/offline/archive")
            self.assertEqual(code, 200)
            for slot in slots:
                self.assertEqual(self.request("/api/offline/remove", json.dumps({"file":slot["file"]}).encode())[0], 200)
            code, result = self.request(url, archive)
            self.assertEqual(code, 200, result)
            for slot, raw in zip(json.loads(result)["slots"], (a,b)):
                self.assertFalse(slot["modified"])
                self.assertEqual(slot["originalSha256"], offline.sha(raw))
                self.assertEqual(self.request("/api/offline/export?file="+slot["file"])[1], raw)
            with patch.object(app, "OFFLINE_MAX_FILES", 2):
                c, _ = offline.edit(a, {"ammo":[dict(ammo_edit(), newValue=42)]})
                self.assertEqual(self.request(url, backup_zip([c]))[0], 400)
            self.assertEqual(len(app.STATE["slots"]), 2)

    def test_compare_and_probe_api(self):
        original = fixture()
        changed, _ = offline.edit(original, {"ammo":[ammo_edit()]})
        body = struct.pack("<I", len(original)) + original + changed
        code, result = self.request("/api/offline/compare", body)
        self.assertEqual(code, 200, result)
        self.assertTrue(json.loads(result)["changedSections"])
        self.assertEqual(self.request("/api/offline/compare", body, {"X-ViceHex-Section":"bad"})[0], 400)
        self.assertEqual(self.request("/api/offline/compare", struct.pack("<I", 999999) + b"ab")[0], 400)
        self.assertEqual(self.request("/api/offline/compare", body, {"Origin":"https://evil.example"})[0], 403)
        code, result = self.request("/api/offline/probe", original)
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(result)["format"], "JSAV")
        self.assertEqual(self.request("/api/offline/probe", b"PKbroken")[0], 400)

    def test_reject_bad_requests(self):
        self.assertEqual(self.request("/api/offline/inspect", fixture(), {"Origin":"https://evil.example"})[0], 403)
        self.assertEqual(self.request("/api/offline/inspect", fixture(), {"Content-Type":"text/plain"})[0], 415)
        self.assertEqual(self.request("/api/offline/inspect", b"")[0], 413)
        self.assertEqual(self.request("/api/offline/edit", b"bad")[0], 400)
        self.assertEqual(self.request("/api/offline/edit", struct.pack("<I", 9999999) + b"{}" + fixture())[0], 400)


if __name__ == "__main__":
    unittest.main()
