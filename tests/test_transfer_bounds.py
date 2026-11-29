"""Offline transfer framing tests using synthetic records, never console data."""
import struct
import unittest
from unittest.mock import Mock, patch

from test_upload_ipv6 import dt_source
from poc import dt_psk_client


class TransferBoundsTests(unittest.TestCase):
    def test_control_chunks_exact_and_sequential(self):
        with patch.object(dt_source, 'recv_record', side_effect=[b'ab', b'cd']) as recv:
            self.assertEqual(dt_source.recv_body(None, None, None, 3, 4), (b'abcd', 5))
            self.assertEqual([c.args[-1] for c in recv.call_args_list], [3, 4])

    def test_control_chunk_bounds(self):
        for chunk in (b'', b'abc'):
            with self.subTest(chunk=chunk), patch.object(dt_source, 'recv_record', return_value=chunk):
                with self.assertRaisesRegex(ValueError, 'chunk length'):
                    dt_source.recv_body(None, None, None, 1, 2)
        with patch.object(dt_source, 'recv_record') as recv:
            with self.assertRaisesRegex(ValueError, 'body size'):
                dt_source.recv_body(None, None, None, 1, dt_source.MAX_CONTROL_BODY + 1)
            recv.assert_not_called()

    def test_registry_allocation_bound(self):
        body = struct.pack('<IIIIQ', 0, 0, 0, 0, dt_source.MAX_CONTROL_BODY + 1)
        with self.assertRaisesRegex(ValueError, 'registry value size'):
            dt_source.user_registry_value(body)

    def test_invalid_record_lengths(self):
        for size in (0, 15, 17, 0x400010):
            sock = Mock()
            sock.recv.return_value = struct.pack('<QQQ', 8, 0, size)
            with self.subTest(size=size), self.assertRaises(ValueError):
                dt_psk_client.recv_record(sock, bytes(16), bytes(4), 0)
            sock.recv.assert_called_once_with(24)

    def test_invalid_authentication_is_recoverable(self):
        sock = Mock()
        sock.recv.side_effect = [struct.pack('<QQQ', 8, 0, 16), bytes(32)]
        with self.assertRaisesRegex(ValueError, 'authentication failed'):
            dt_psk_client.recv_record(sock, bytes(16), bytes(4), 0)

    def test_echo_sequence_and_chunk_validation(self):
        sock = Mock()
        header = struct.pack('<BBHIQ', 0x92, 0, 0, 0, 4)
        with patch.object(dt_source, 'recv_exact', return_value=bytes(64)), \
             patch.object(dt_source, 'derive_session', return_value=(b'k', b'k', b'n', b'n')), \
             patch.object(dt_source, 'recv_record', side_effect=[b'', header, b'ab', b'cd']) as recv, \
             patch.object(dt_source, 'send_record') as send:
            dt_source.serve_data(sock, None, None)
            self.assertEqual([c.args[-1] for c in recv.call_args_list], [0, 1, 2, 3])
            self.assertEqual([c.args[-1] for c in send.call_args_list][1:], [b'ab', b'cd'])
        with patch.object(dt_source, 'recv_exact', return_value=bytes(64)), \
             patch.object(dt_source, 'derive_session', return_value=(b'k', b'k', b'n', b'n')), \
             patch.object(dt_source, 'recv_record', side_effect=[b'', header, b'oversize']), \
             patch.object(dt_source, 'send_record'):
            with self.assertRaisesRegex(ValueError, 'echo chunk length'):
                dt_source.serve_data(sock, None, None)
