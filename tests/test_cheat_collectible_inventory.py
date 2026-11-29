"""Offline fixtures for cheat unlocks, collectible tables and inventory validation."""
import json
import unittest

from test_feature_roundtrip import container, wrapped, stats, record, challenge_section, stat_view, OTHER
import challenges as ch
import collectibles2 as co
import featurelib as fl
import guns
import gundata
import compendium
import money
import savedit


class CheatTests(unittest.TestCase):
    def fixture(self, missing=False, duplicate=False):
        ids = list(ch.BY_UNLOCK)
        if missing:
            ids.pop()
        if duplicate:
            ids.append(ids[0])
        ids.append(ch.MARKER)
        def unlocks(h, values, states):
            return wrapped(h, {ch.K_UNLOCK_IDS: {'$content': 'int_array', '$data': values},
                               ch.K_UNLOCK_STATES: {'$content': 'char_array', '$data': states}})
        states = [9] * len(ids)
        states[-1] = 0
        return container([(ch.SEC, challenge_section([(ch.CHEAT_SET, [record(i) for i in sorted(ch.CHEAT_IDS)])])),
                          (0x6df5d2cf, unlocks(0x6df5d2cf, ids[:36], states[:36])),
                          (0x7f587594, unlocks(0x7f587594, ids[36:], states[36:])),
                          (OTHER, {'keep': 1})])

    def test_all_61_preserve_other_bits_and_super_jump(self):
        data = self.fixture()
        choice = {'cheats': 'all', 'story_flag': True}
        out, _ = ch.apply_cheats(data, choice)
        r = ch.read_cheats(out)
        self.assertIsNone(r['problem'])
        self.assertEqual((r['unlocked'], r['done'], len(r['cheats'])), (61, 61, 61))
        self.assertTrue(all(c['state'] == 11 and c['trackerDone'] for c in r['cheats']))
        self.assertEqual(r['storyFlag']['state'], 2)
        self.assertEqual(ch.apply_cheats(out, choice), (out, []))
        self.assertEqual(savedit.section(data, OTHER), savedit.section(out, OTHER))
        self.assertEqual(ch.read_cheats(data)['unlocked'], 0)

    def test_single_unlock_and_refusals(self):
        data = self.fixture()
        uid = next(iter(ch.BY_UNLOCK))
        out, _ = ch.apply_cheats(data, {'cheats': [fl.hexid(uid)]})
        r = ch.read_cheats(out)
        self.assertEqual((r['unlocked'], r['done']), (1, 1))
        self.assertFalse(r['storyFlag']['set'])
        for bad in (self.fixture(missing=True), self.fixture(duplicate=True)):
            with self.assertRaisesRegex(fl.FeatureError, 'cheats_layout'):
                ch.apply_cheats(bad, {'cheats': 'all'})
        with self.assertRaisesRegex(fl.FeatureError, 'not_editable'):
            ch.apply_cheats(data, {'cheats': ['0c7d4ae2']})


class CollectibleTests(unittest.TestCase):
    def fixture(self):
        def table(name, keys):
            keys = list(dict.fromkeys(keys))
            keys += [i for i in range(1, co.N_ENTRIES[name] + 1) if i not in keys][:co.N_ENTRIES[name]-len(keys)]
            return {k: {'$content': 'int_array', '$data': keys if k == co.K_KEYS else [0]*len(keys)}
                    for k in co.COLS[name]}
        u = table('U', list(co.MAGAZINES.values()) + list(co.MAGAZINE_UNNAMED.values()) +
                  list(co.WATCHES.values()) + list(co.BOOKSWAPS.values()))
        i = table('I', co.CARDS)
        spawn = 1700000000
        for key in reversed(co.SPAWN_PATH):
            spawn = {key: spawn}
        rows = [('float', co.TP, q, 'story000', 0.0) for q in (0, 'booksandmagazines', 'styles', 'soldsportscards')]
        rows += [('int32', co.NC, q, 'story000', 0) for q in ('collectibles', 'collectiblecards')]
        return container([(co.SEC, wrapped(co.SEC, {co.K_U: u, co.K_I: i})),
                          (co.SPAWN, spawn), (fl.STATS, stats(rows)), (OTHER, {'keep': 1})])

    def test_all_cards_and_magazines(self):
        data = self.fixture()
        choice = {'categories': ['cards', 'magazines'], 'card_items': 'skip'}
        out, _ = co.apply(data, choice)
        st = stat_view(out)
        self.assertEqual(st.value(co.NC, 'collectiblecards'), 480)
        self.assertEqual(st.value(co.NC, 'collectibles'), 480)
        self.assertEqual(st.value(co.TP, 'soldsportscards'), 100.0)
        self.assertAlmostEqual(st.value(co.TP, 'booksandmagazines'),
                               fl.pct32(len(co.MAGAZINES)+len(co.MAGAZINE_UNNAMED), 30), places=5)
        self.assertEqual(co.apply(out, choice), (out, []))
        self.assertEqual(savedit.section(data, OTHER), savedit.section(out, OTHER))

    def test_required_opt_ins(self):
        for choice, code in (({'categories': ['cards']}, 'card_items_unknown'),
                             ({'categories': ['watches']}, 'watch_items_unknown'),
                             ({'categories': ['bookswaps']}, 'unproven_format'),
                             ({'categories': ['underwater']}, 'split_unknown')):
            with self.subTest(choice=choice), self.assertRaisesRegex(fl.FeatureError, code):
                co.apply(self.fixture(), choice)


class InventoryTests(unittest.TestCase):
    def inventory(self, who):
        typed = lambda values: {'$content': 'int_array', '$data': values}
        inv = {guns.K_INV_ID: guns.INVENTORY_ID[who]}
        for li, key in enumerate(guns.LISTS, 1):
            values = {}
            if li == 1:
                values = dict(zip(guns.MAIN_COLUMNS, [101, 0, guns.CONTAINER, guns.CONTAINER_SLOT, 1, False]))
            if li == 5:
                values = dict(zip(guns.MAIN_COLUMNS, [100, 0, guns.ROOT_ITEM, guns.ROOT_SLOT[who], 1, False]))
            inv[key] = {k: ([values[k]] if k in values else []) if k in guns.BOOL_COLUMNS
                        else typed([values[k]] if k in values else [])
                        for k in (guns.WEAPON_COLUMNS if li == 3 else guns.MAIN_COLUMNS)}
        inv.update({money.K_ITEMS: typed([1, 5]), money.K_PARENTS: typed([100]), guns.K_HISTORY: []})
        return inv

    def test_inventory_layout_and_refusals(self):
        inv = self.inventory('lucia')
        view = guns._view(inv, 'lucia')
        self.assertEqual((view['root'], view['container'], len(view['items'])), (100, 101, 2))
        inv[money.K_ITEMS]['$data'] = [1, 1]
        with self.assertRaisesRegex(fl.FeatureError, 'inventory_damaged'):
            guns._view(inv, 'lucia')

    def test_inventory_dangling_parent(self):
        inv = self.inventory('jason')
        inv[money.K_PARENTS]['$data'] = [999]
        with self.assertRaisesRegex(fl.FeatureError, 'inventory_damaged'):
            guns._view(inv, 'jason')

    def test_weapon_roundtrip_preserves_other_character(self):
        invs = [self.inventory(who) for who in ('lucia', 'jason')]
        spec = next(sp for sp in guns.OFFERED['lucia'] if sp not in gundata.THROWN)
        thrown = next(sp for sp in guns.OFFERED['lucia'] if sp in gundata.THROWN)
        ids = [guns.J(sp) for sp in (spec, thrown)]
        comp = wrapped(compendium.SEC, {compendium.K_LIST: [
            {compendium.K_TYPE: typ,
             compendium.K_NAMES: {'$data': ids if typ == compendium.T_WEAPONS else []},
             compendium.K_FLAGS: {'$data': [1, 1] if typ == compendium.T_WEAPONS else []}}
            for typ in range(7)]})
        data = container([(money.SEC_INV, wrapped(money.SEC_INV, {guns.K_INVS: invs})),
                          (compendium.SEC, comp), (OTHER, {'keep': 1})])
        choice = {'lucia': [fl.hexid(i) for i in ids]}
        out, log = guns.apply(data, choice)
        _, after = guns._inventories(savedit.section(out, money.SEC_INV))
        view = guns._view(after[0], 'lucia')
        self.assertEqual(view['weapons'], set(ids))
        self.assertEqual(view['history'], [guns.J(spec)])
        self.assertEqual(len(view['items']), 2 + guns.rows_of(spec) + guns.rows_of(thrown))
        self.assertEqual(after[1], invs[1])
        self.assertEqual(guns.apply(out, choice), (out, []))
        self.assertEqual(savedit.section(out, OTHER), savedit.section(data, OTHER))
        self.assertEqual(savedit.section(out, compendium.SEC), savedit.section(data, compendium.SEC))
