"""HTTP regression tests: isolated loopback server, synthetic state, no console or service."""
import http.client
import json
from pathlib import Path
import sys
import threading
import unittest
from unittest.mock import patch
from http.server import ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'vendor')]
import app


class ApiValidationTests(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={'poll_interval': .02}, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.thread.join, 3)
        self.addCleanup(self.server.shutdown)
        self.state = patch.dict(app.STATE, {'console': {'name': 'synthetic'}, 'session': 'synthetic',
                                          'slots': [{'file': 'fixture'}, {'file': 'other'}]})
        self.state.start()
        self.addCleanup(self.state.stop)
        self.auth = patch.object(app.G, 'key', 'synthetic')
        self.auth.start()
        self.addCleanup(self.auth.stop)
        self.job = patch.object(app, 'start_job', return_value=123)
        self.start_job = self.job.start()
        self.addCleanup(self.job.stop)

    def post(self, path, body, raw=False, headers=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=3)
        try:
            conn.request('POST', path, body=body if raw else json.dumps(body),
                         headers={'Content-Type': 'application/json', **(headers or {})})
            response = conn.getresponse()
            return response.status, json.loads(response.read())
        finally:
            conn.close()

    def check_error(self, path, body, status, error, **kwargs):
        code, result = self.post(path, body, **kwargs)
        self.assertEqual((code, result.get('error')), (status, error), (path, body, result))
        self.start_job.assert_not_called()

    def test_patch_many_requires_signin(self):
        app.G.key = None
        self.check_error('/api/patch-many', {'items': [{'slot': 'fixture'}]}, 409, 'not_signed_in')
        self.check_error('/api/patch', {'slot': 'fixture'}, 409, 'not_signed_in')

    def test_patch_many_with_signin(self):
        self.assertEqual(self.post('/api/patch-many', {'items': [{'slot': 'fixture'}]}), (200, {'job': 123}))
        self.start_job.assert_called_once()

    def test_patch_with_signin(self):
        self.assertEqual(self.post('/api/patch', {'slot': 'fixture'}), (200, {'job': 123}))
        self.start_job.assert_called_once()

    def test_non_object_bodies(self):
        for route in ('/api/patch', '/api/patch-many', '/api/copy-edits', '/api/preview'):
            for body in ([], [1], None, False, 0, 'bad'):
                with self.subTest(route=route, body=body):
                    self.check_error(route, body, 400, 'bad_request')

    def test_malformed_json(self):
        self.check_error('/api/patch', '{', 400, 'bad_request', raw=True)

    def test_unknown_route_before_state_guards(self):
        app.STATE.update(console=None, session=None)
        self.check_error('/api/unknown', {}, 404, 'not_found')
        app.STATE.update(console={'name': 'synthetic'})
        self.check_error('/api/unknown?x=1', {}, 404, 'not_found')

    def test_unknown_route_with_invalid_json(self):
        self.check_error('/api/unknown', '{', 404, 'not_found', raw=True)

    def test_oversized_body_refused_before_read(self):
        self.check_error('/api/patch', '', 413, 'request_too_large', raw=True,
                         headers={'Content-Length': str(16 * 1024 * 1024 + 1)})

    def test_unknown_route_still_checks_origin(self):
        self.check_error('/api/unknown', {}, 403, 'forbidden', headers={'Origin': 'https://invalid.example'})

    def test_console_switch_refused_during_job(self):
        with patch.dict(app.JOB, status='running'), patch.object(app, 'probe_host') as probe:
            self.check_error('/api/console', {'host': '127.0.0.1'}, 409, 'busy')
            probe.assert_not_called()

    def test_patch_invalid_slot(self):
        for slot in ([], {}, 1, ''):
            self.check_error('/api/patch', {'slot': slot}, 400, 'bad_request')
        self.check_error('/api/patch', {'slot': 'absent'}, 409, 'bad_slot')

    def test_batch_invalid_slot_types(self):
        for slot in ([], {'bad': True}, 1, ''):
            self.check_error('/api/patch-many', {'items': [{'slot': slot}]}, 400, 'bad_request')

    def test_batch_duplicate_or_unknown_slot(self):
        self.check_error('/api/patch-many', {'items': [{'slot': 'fixture'}, {'slot': 'fixture'}]}, 409, 'bad_slot')
        self.check_error('/api/patch-many', {'items': [{'slot': 'absent'}]}, 409, 'bad_slot')

    def test_copy_invalid_arguments(self):
        for body in ({'from': [], 'to': ['other']}, {'from': 'fixture', 'to': {}},
                     {'from': 'fixture', 'to': ['other'], 'edits': []}):
            self.check_error('/api/copy-edits', body, 400, 'bad_request')

    def test_preview_invalid_file(self):
        self.check_error('/api/preview', {'file': []}, 400, 'bad_request')
        self.check_error('/api/preview', {'file': 'absent'}, 409, 'no_slot')


if __name__ == '__main__':
    unittest.main()
