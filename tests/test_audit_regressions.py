"""Offline regression tests for the November 29 audit."""
import contextlib
import io
import hashlib
import http.client
import ipaddress
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'scripts'), str(ROOT / 'vendor')]
import app
import garlic
import sign_release


class IPv6Tests(unittest.TestCase):
    def test_strict_authority(self):
        with patch.object(app, 'OK_HOSTS', ['localhost', '127.0.0.1', '::1']):
            for value in ('localhost', '127.0.0.1:7283', '[::1]', '[::1]:7283'):
                with self.subTest(value=value):
                    self.assertTrue(app.allowed_authority(value))
            for value in ('::1', '[::1]:0', '[::1]:65536', '[::1]:abc',
                          '[::1]evil', '[::1]@evil.test', 'localhost:7283@evil.test',
                          'localhost:7283/path', 'localhost.evil.test', 'localhost:7283:1',
                          'localhost:7283?query', 'localhost:7283#fragment', 'localhost:'):
                with self.subTest(value=value):
                    self.assertFalse(app.allowed_authority(value))

    def test_ipv6_real_http(self):
        with patch.multiple(app, BIND='::1', PORT=0, OK_HOSTS=['127.0.0.1', 'localhost', '::1'],
                            ALLOW_NETS=[ipaddress.ip_network('::1/128')]):
            try:
                server = app.make_server()
            except OSError as exc:
                self.skipTest('IPv6 loopback unavailable: %s' % exc)
            self.addCleanup(server.server_close)
            thread = threading.Thread(target=server.serve_forever,
                                      kwargs={'poll_interval': .02}, daemon=True)
            thread.start()
            self.addCleanup(thread.join, 3)
            self.addCleanup(server.shutdown)
            port = server.server_address[1]
            with patch.object(app, 'PORT', port):
                self.assertEqual(app.ui_url(), 'http://[::1]:%d' % port)
                def request(method, headers):
                    conn = http.client.HTTPConnection('::1', port, timeout=3)
                    try:
                        conn.request(method, '/api/state' if method == 'GET' else '/api/unknown',
                                     body=None if method == 'GET' else '{}', headers=headers)
                        response = conn.getresponse()
                        response.read()
                        return response.status
                    finally:
                        conn.close()
                origin = app.ui_url()
                self.assertEqual(request('GET', {'Origin': origin}), 200)
                self.assertEqual(request('POST', {'Origin': origin}), 404)
                self.assertEqual(request('GET', {'Origin': origin + '/bad'}), 403)
                self.assertEqual(request('GET', {'Host': 'evil.test'}), 403)
                with patch.object(app, 'ALLOW_NETS', [ipaddress.ip_network('127.0.0.0/8')]):
                    self.assertEqual(request('GET', {}), 403)


class SigningTests(unittest.TestCase):
    def test_restore_private_key_and_sign_twice(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            key = root / 'ed25519.key'
            pub = key.with_suffix('.pub')
            with contextlib.redirect_stdout(io.StringIO()):
                sign_release.keygen(key)
            expected = sign_release.read_public(pub)
            pub.unlink()
            folder = root / 'release'
            folder.mkdir()
            # This is the manual signing tool's supported archive format.
            asset = folder / 'ViceHex-1.36.4-windows-x64.zip'
            asset.write_bytes(b'synthetic archive')
            digest = hashlib.sha256(asset.read_bytes()).hexdigest()
            (folder / sign_release.SUMS).write_text(digest + '  ' + asset.name + '\n', encoding='ascii')
            sign_release.sign(folder, key, pub)
            self.assertEqual(pub.read_text('ascii'), expected.hex() + '\n')
            self.assertEqual(sign_release.read_public(pub), expected)
            self.assertEqual(sign_release.check_folder(folder, expected), '1.36.4')
            sign_release.sign(folder, key, pub)
            self.assertEqual(sign_release.check_folder(folder, expected), '1.36.4')


class CurlTests(unittest.TestCase):
    def test_body_not_interpreted_as_headers(self):
        body = b'HTTP/1.1 503 Fake\r\nRetry-After: 999\r\n\r\npayload\n'
        client = garlic.Garlic(proxy='')
        def run(cmd, **kwargs):
            path = Path(cmd[cmd.index('-D') + 1])
            path.write_bytes(b'HTTP/1.1 200 Connection established\r\n\r\n'
                             b'HTTP/1.1 100 Continue\r\n\r\n'
                             b'HTTP/2 429 Too Many Requests\r\nRetry-After: 7\r\n\r\n')
            return subprocess.CompletedProcess(cmd, 0, body + b'\n429', b'')
        with patch.object(garlic.subprocess, 'run', side_effect=run):
            self.assertEqual(client._curl(['https://example.invalid'], key=False),
                             (429, {'retry-after': '7'}, body))

    def test_download_output_stays_separate(self):
        client = garlic.Garlic(proxy='')
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'download'
            def run(cmd, **kwargs):
                Path(cmd[cmd.index('-D') + 1]).write_bytes(b'HTTP/2 200 OK\r\nContent-Type: application/zip\r\n\r\n')
                Path(cmd[cmd.index('-o') + 1]).write_bytes(b'binary')
                return subprocess.CompletedProcess(cmd, 0, b'\n200', b'')
            with patch.object(garlic.subprocess, 'run', side_effect=run):
                self.assertEqual(client._curl(['https://example.invalid', '-o', str(target)], key=False),
                                 (200, {'content-type': 'application/zip'}, b''))
            self.assertEqual(target.read_bytes(), b'binary')

    def test_result_download_preserves_previous_on_network_failure(self):
        client = garlic.Garlic(proxy='')
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'result.zip'
            target.write_bytes(b'old result')
            def fail(args):
                Path(args[-1]).write_bytes(b'partial')
                raise garlic.GarlicError('network: disconnected')
            with patch.object(client, '_curl', side_effect=fail):
                with self.assertRaisesRegex(garlic.GarlicError, 'disconnected'):
                    client._result('fixture', str(target))
            self.assertEqual(target.read_bytes(), b'old result')
            self.assertEqual(list(Path(tmp).iterdir()), [target])

    def test_result_download_http_error_and_success(self):
        client = garlic.Garlic(proxy='')
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'result.zip'
            target.write_bytes(b'old result')
            def response(status, data):
                def run(args):
                    Path(args[-1]).write_bytes(data)
                    return status, {}, b''
                return run
            for status, data in ((503, b'error'), (200, b'')):
                with patch.object(client, '_curl', side_effect=response(status, data)):
                    with self.assertRaises(garlic.GarlicError):
                        client._result('fixture', str(target))
                self.assertEqual(target.read_bytes(), b'old result')
            with patch.object(client, '_curl', side_effect=response(200, b'complete')):
                client._result('fixture', str(target))
            self.assertEqual(target.read_bytes(), b'complete')


if __name__ == '__main__':
    unittest.main()
