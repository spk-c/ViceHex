"""Tests for the public UI asset allowlist."""
import http.client
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from http.server import ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'vendor')]
import app


class StaticAssetsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.ui = self.root / 'ui'
        self.ui.mkdir()
        (self.ui / 'index.html').write_text('demo index', encoding='utf-8')
        (self.ui / 'app.js').write_text('demo script', encoding='utf-8')
        (self.ui / 'app.js.bak.123').write_text('private backup', encoding='utf-8')
        (self.ui / 'private.json').write_text('private config', encoding='utf-8')
        (self.ui / 'art').mkdir()
        (self.ui / 'art' / 'logo.svg').write_text('<svg/>', encoding='utf-8')
        (self.ui / 'art' / 'private.key').write_text('private file', encoding='utf-8')
        (self.root / 'outside.txt').write_text('outside', encoding='utf-8')

    def test_allowlist(self):
        assets = app.ui_assets(self.ui)
        self.assertEqual(set(assets), {'/', '/index.html', '/app.js', '/art/logo.svg'})
        self.assertEqual(assets['/'][1], 'text/html; charset=utf-8')
        self.assertEqual(assets['/art/logo.svg'][1], 'image/svg+xml')

    def test_symlink_not_served(self):
        try:
            (self.ui / 'art' / 'outside.txt').symlink_to(self.root / 'outside.txt')
        except OSError:
            self.skipTest('Creating symlinks requires platform privileges')
        self.assertNotIn('/art/outside.txt', app.ui_assets(self.ui))

    def test_real_ui_resources(self):
        assets = app.ui_assets(ROOT / 'ui')
        for path in ('/', '/app.js', '/i18n.js', '/vicehex.css', '/art/vicehex-mark.svg',
                     '/art/pictures.js', '/i18n/de.json', '/fonts/onest-text.woff2'):
            self.assertIn(path, assets)
        self.assertFalse(any('.bak.' in path for path in assets))

    def test_http_only_serves_allowlisted_assets(self):
        with patch.object(app, 'UI_ASSETS', app.ui_assets(self.ui)):
            server = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
            thread = threading.Thread(target=server.serve_forever,
                                      kwargs={'poll_interval': .02}, daemon=True)
            thread.start()
            try:
                def get(path):
                    conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=3)
                    try:
                        conn.request('GET', path)
                        r = conn.getresponse()
                        return r.status, r.getheader('Content-Type'), r.read()
                    finally:
                        conn.close()
                self.assertEqual(get('/'), (200, 'text/html; charset=utf-8', b'demo index'))
                self.assertEqual(get('/app.js?v=1')[0], 200)
                for path in ('/app.js.bak.123', '/private.json', '/art/private.key',
                             '/../outside.txt', '/%2e%2e/outside.txt', '/art/../app.js'):
                    with self.subTest(path=path):
                        self.assertEqual(get(path)[0], 404)
                (self.ui / 'app.js').unlink()
                self.assertEqual(get('/app.js')[0], 404)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(3)
