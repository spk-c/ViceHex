"""Synthetic container validation, world and fog round-trip tests."""
import calendar
import json
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
import activities
import challenges
import featurelib as fl
import fog
import levels
import money
import player
import savedit
import world
from test_editor_roundtrip import fixture, OTHER


def container(sections):
    out = bytearray(b'JSAV' + struct.pack('<III', 3, len(sections), 0) + b'\0' * (20 * len(sections)))
    for i, (h, value) in enumerate(sections):
        payload = json.dumps(value, separators=(',', ':')).encode()
        struct.pack_into('<IIIII', out, 16 + 20 * i, h, 1, 0, len(out), len(payload))
        out += payload
    return bytes(out + b'\0' * 4)


def change_u32(data, offset, value):
    out = bytearray(data)
    struct.pack_into('<I', out, offset, value)
    return bytes(out)


class ContainerTests(unittest.TestCase):
    def test_bad_layouts(self):
        data = fixture()
        first_offset = struct.unpack_from('<I', data, 28)[0]
        bad = {
            'short header': b'JSAV',
            'no sections': b'JSAV' + struct.pack('<III', 3, 0, 0),
            'huge count': change_u32(data, 8, 0xffffffff),
            'truncated table': data[:45],
            'header overlap': change_u32(data, 28, 16),
            'section overlap': change_u32(data, 48, first_offset),
            'zero size': change_u32(data, 32, 0),
            'outside file': change_u32(data, 32, len(data)),
            'duplicate section': change_u32(data, 36, money.SEC_INV),
            'truncated payload': data[:-8],
        }
        for label, blob in bad.items():
            with self.subTest(label=label):
                with self.assertRaisesRegex(money.SaveError, 'layout_changed'):
                    money._load(blob)
                with self.assertRaisesRegex(money.SaveError, 'layout_changed'):
                    savedit.section(blob, money.SEC_INV)

    def test_feature_readers_refuse_invalid_container(self):
        for reader in (world.read, player.read, levels.read, fog.read, challenges.read, activities.read):
            with self.subTest(reader=reader.__module__), self.assertRaises(money.SaveError):
                reader(b'JSAV')


class WorldTests(unittest.TestCase):
    def setUp(self):
        clock = dict(zip(world.K.values(), (6, 30, 0, 12, 4, 2026)))
        def wrap(h, val):
            return {world.CODE: {fl.key(h): val}}
        self.data = container([
            (world.SIMPLE, wrap(world.SIMPLE, clock)),
            (world.PERSIST, wrap(world.PERSIST, clock)),
            (world.SPAWN, {world.SCRIPT: {fl.key(world.SPAWN): {'$0x45a134ec': {
                world.SPAWN_DATA: {world.LAST_TIME: calendar.timegm((2026, 5, 12, 6, 30, 0))}}}}}),
            (world.PED, wrap(world.PED, {world.HEALTH: 80.0})),
            (world.LOOKS, wrap(world.LOOKS, {world.OUTFITS: {'lucia': {world.ARMOUR_PARTS: {
                'part': {world.ARMOUR: 5.0, world.MAX_ARMOUR: 25.0}}}}})),
            (OTHER, {'keep': 'unchanged'}),
        ])

    def test_world_roundtrip(self):
        out, log = world.apply(self.data, {'time': {'hour': 22, 'minute': 15},
                                          'health': 200, 'armour': 'full'})
        self.assertEqual(len(log), 3)
        info = world.read(out)
        self.assertEqual((info['health'], info['armour']), (200, 25))
        self.assertEqual(info['clock'], dict(hour=22, minute=15, second=0, day=12, month=5, year=2026))
        persist = json.loads(savedit.section(out, world.PERSIST))[world.CODE][fl.key(world.PERSIST)]
        self.assertEqual(persist[world.K['hour']], 22)
        self.assertEqual(persist[world.K['minute']], 15)
        spawn = json.loads(savedit.section(out, world.SPAWN))
        for key in world._spawn():
            spawn = spawn[key]
        self.assertEqual(spawn[world.LAST_TIME], calendar.timegm((2026, 5, 12, 22, 15, 0)))
        self.assertEqual(savedit.section(out, OTHER), savedit.section(self.data, OTHER))
        self.assertEqual(world.read(self.data)['health'], 80)

    def test_bad_world_values(self):
        for choice in ({'health': 0}, {'health': 251}, {'time': {'hour': 24, 'minute': 0}}):
            with self.subTest(choice=choice), self.assertRaises(world.WorldError):
                world.apply(self.data, choice)


class FogTests(unittest.TestCase):
    def data(self, entries, version=9):
        return container([(fog.SEC, {fl.CODE: {fl.key(fog.SEC): {fog.K_VERSION: version, fog.K_LIST: entries}}}),
                          (OTHER, {'keep': 1})])

    def test_append_and_idempotence(self):
        unknown = next(i for i in range(1000) if i not in fog.KNOWN)
        original = self.data([{fog.K_ID: unknown, fog.K_TYPE: 1}])
        out, log = fog.apply(original, 'known')
        self.assertTrue(log)
        self.assertEqual(fog.read(out)['regions'], len(fog.KNOWN) + 1)
        self.assertEqual(fog.read(out)['unknown'], 1)
        self.assertEqual(fog.read(out)['missing'], 0)
        self.assertEqual(fog.apply(out, 'known'), (out, []))
        self.assertEqual(savedit.section(out, OTHER), savedit.section(original, OTHER))
        self.assertEqual(fog.read(original)['regions'], 1)

    def test_wrong_version_and_duplicate(self):
        entry = {fog.K_ID: fog.ORDER[0], fog.K_TYPE: fog.KNOWN[fog.ORDER[0]]}
        for data, error in ((self.data([], 8), 'fog_version'),
                            (self.data([entry, entry]), 'fog_repeat')):
            with self.subTest(error=error), self.assertRaisesRegex(fl.FeatureError, error):
                fog.apply(data, 'known')
