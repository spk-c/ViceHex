"""Synthetic JSAV round-trip and refusal tests for stats and ammunition."""
import json
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
import money
import savedit

GROUP = '$0x085ee24c'
OTHER = 0x12345678


def encoded(obj):
    return json.dumps(obj, separators=(',', ':')).encode()


def fixture():
    stat = {savedit.K_BASE: [0, 0, 0], savedit.K_QUAL: [0, 0, 0],
            savedit.K_OWNER: [0, 1, 2], savedit.K_VAL: [30, 10, 20]}
    stat_root = {GROUP: stat, savedit.T_BASE: [money.joaat('sidetaskscompleted')],
                 savedit.T_QUAL: [0], savedit.T_OWNER: [0, money.joaat('charlucia'), money.joaat('charjason')]}
    inv = []
    for amount in (5, 15):
        inv.append({money.K_MAIN: {money.K_GUID: [100], money.K_PARENT: [0],
                                    money.K_ITEM: [money.joaat('ammo_pistol')],
                                    money.K_SLOT: [savedit.SLOT_AMMO], money.K_QTY: [amount],
                                    money.K_FLAG: [0]}, money.K_ITEMS: [1], money.K_PARENTS: [0]})
    sections = [(money.SEC_INV, encoded({'$0x7a47cb05': {'$0xd3f59a5e': {'$0x789bdd41': inv}}})),
                (money.SEC_STAT, encoded({'$0x7a47cb05': {'$0x0635cbd9': stat_root}})),
                (OTHER, encoded({'untouched': [1, 2, 3]}))]
    out = bytearray(b'JSAV' + struct.pack('<III', 3, len(sections), 0) + b'\0' * (20 * len(sections)))
    for i, (key, payload) in enumerate(sections):
        struct.pack_into('<IIIII', out, 16 + 20 * i, key, 1, 0, len(out), len(payload))
        out += payload
    out += b'\0' * 4
    return bytes(out)


def stat_edit(value=40, old=10, row=1):
    return {'group': GROUP, 'row': row, 'base': 0, 'qual': 0,
            'owner': row, 'value': old, 'newValue': value}


def ammo_edit(value=100, old=5, inv=0):
    return {'inv': inv, 'idx': 0, 'value': old, 'newValue': value}


class EditorRoundTripTests(unittest.TestCase):
    def setUp(self):
        self.original = fixture()

    def stats(self, data):
        groups, _ = savedit.stat_rows(savedit.section(data, money.SEC_STAT))
        return groups[GROUP]['value']

    def ammo(self, data):
        return [r['value'] for r in savedit.ammo(savedit.section(data, money.SEC_INV))]

    def test_stats_recompute_total(self):
        result, log = savedit.apply(self.original, {'stats': [stat_edit()]})
        self.assertEqual(self.stats(result), [60, 40, 20])
        self.assertEqual(self.stats(self.original), [30, 10, 20])
        self.assertEqual(savedit.section(result, OTHER), savedit.section(self.original, OTHER))
        self.assertEqual({row['what'] for row in log}, {'stat', 'stat_total'})

    def test_ammo_change_only_selected_character(self):
        result, log = savedit.apply(self.original, {'ammo': [ammo_edit()]})
        self.assertEqual(self.ammo(result), [100, 15])
        self.assertEqual(self.ammo(self.original), [5, 15])
        self.assertEqual(savedit.section(result, money.SEC_STAT), savedit.section(self.original, money.SEC_STAT))
        self.assertEqual(len(log), 1)

    def test_combined_edits_preserve_unrelated_section(self):
        edits = {'stats': [stat_edit()], 'ammo': [ammo_edit()]}
        result, _ = savedit.apply(self.original, edits)
        self.assertEqual(self.ammo(result), [100, 15])
        self.assertEqual(self.stats(result), [60, 40, 20])
        self.assertEqual(savedit.section(result, OTHER), savedit.section(self.original, OTHER))
        self.assertEqual(savedit.apply(self.original, edits)[0], result)

    def test_stale_ammo(self):
        with self.assertRaisesRegex(money.SaveError, 'stale_item'):
            savedit.apply(self.original, {'ammo': [ammo_edit(old=999)]})

    def test_stale_stats(self):
        with self.assertRaisesRegex(money.SaveError, 'stale_item'):
            savedit.apply(self.original, {'stats': [stat_edit(old=999)]})

    def test_ammo_bounds(self):
        for value in (0, 101, -1):
            with self.subTest(value=value), self.assertRaisesRegex(money.SaveError, 'out_of_range'):
                savedit.apply(self.original, {'ammo': [ammo_edit(value)]})

    def test_stats_bounds(self):
        for value in (-1, 2**31):
            with self.subTest(value=value), self.assertRaisesRegex(money.SaveError, 'out_of_range'):
                savedit.apply(self.original, {'stats': [stat_edit(value)]})

    def test_numeric_type_refusals(self):
        for value in (True, 1.5, '100'):
            with self.subTest(value=value):
                with self.assertRaisesRegex(money.SaveError, 'bad_value'):
                    savedit.apply(self.original, {'stats': [stat_edit(value)]})
                with self.assertRaisesRegex(money.SaveError, 'bad_value'):
                    savedit.apply(self.original, {'ammo': [ammo_edit(value)]})

    def test_failed_second_edit_leaves_original_intact(self):
        with self.assertRaises(money.SaveError):
            savedit.apply(self.original, {'ammo': [ammo_edit()], 'stats': [stat_edit(-1)]})
        self.assertEqual(self.ammo(self.original), [5, 15])
        self.assertEqual(self.stats(self.original), [30, 10, 20])
