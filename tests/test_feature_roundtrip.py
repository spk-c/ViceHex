"""Synthetic feature fixtures; no real saves or network services."""
import json
import unittest

from test_save_validation import container, OTHER
import activities
import challenges
import checklist
import featurelib as fl
import levels
import money
import player
import savedit


def wrapped(h, root):
    return {fl.CODE: {fl.key(h): root}}


def stats(rows):
    # Rows are (type, base, qualifier, owner, value).
    bases = list(dict.fromkeys(fl.h(r[1]) for r in rows))
    quals = list(dict.fromkeys([0] + [fl.h(r[2]) for r in rows]))
    owners = list(dict.fromkeys([fl.h('story000'), fl.h('charlucia'), fl.h('charjason')] +
                                [fl.h(r[3]) for r in rows]))
    root = {savedit.T_BASE: bases, savedit.T_QUAL: quals, savedit.T_OWNER: owners}
    for typ, b, q, o, v in rows:
        key = next(k for k, t in savedit.GROUP_TYPES.items() if t == typ)
        g = root.setdefault(key, {k: [] for k in (savedit.K_BASE, savedit.K_QUAL, savedit.K_OWNER, savedit.K_VAL)})
        for k, val in zip((savedit.K_BASE, savedit.K_QUAL, savedit.K_OWNER, savedit.K_VAL),
                          (bases.index(fl.h(b)), quals.index(fl.h(q)), owners.index(fl.h(o)), v)):
            g[k].append(val)
    return wrapped(fl.STATS, root)


def stat_view(data):
    return fl.Stats(savedit.section(data, fl.STATS))


def hashed(i):
    return {'$data': '0x%08x' % fl.h(i)}


def record(i, done=False, param=None):
    return {'$type': '0x11111111', challenges.K_ID: hashed(i), challenges.K_DONE: done,
            challenges.K_PARAM: param if param is not None else {'$type': '0x209f39e2'}}


def tracker(base, qual=0, score=0):
    return {challenges.K_SCORE: score, challenges.K_SRC: {
        challenges.K_BASE: hashed(base), challenges.K_ITEM: hashed(qual),
        challenges.K_SCOPE: hashed('story000')}}


def challenge_section(sets):
    return wrapped(challenges.SEC, {challenges.K_SETS: [
        {challenges.K_SETID: hashed(sid), challenges.K_LIST: records} for sid, records in sets]})


class LevelsTests(unittest.TestCase):
    def fixture(self):
        rows = []
        recs = {}
        for who, owner in levels.OWNER.items():
            recs[levels.RECORD[who]] = {}
            for attr in levels.ATTRS:
                recs[levels.RECORD[who]][levels.LEVEL[attr]] = 1
                recs[levels.RECORD[who]][levels.POINTS[attr]] = 12
                rows.append(('int32', 'currentlevel', attr, owner, 1))
                if attr in levels.KEEP_COUNTS:
                    rows.extend([('int32', 'numlevelups', attr, owner, 2),
                                 ('int32', 'numleveldowns', attr, owner, 1)])
        a, b, c = levels.PATH
        return container([(levels.SEC, {a: {b: {c: recs}}}), (fl.STATS, stats(rows)),
                          (OTHER, {'keep': 1})])

    def test_levels_mirrors_and_reset(self):
        data = self.fixture()
        choice = {'lucia': {'cardio': 3, 'muscle': 4}}
        out, log = levels.apply(data, choice)
        self.assertEqual(len(log), 2)
        r = levels.read(out)
        self.assertIsNone(r['problem'])
        self.assertEqual(r['characters'][0]['levels']['cardio']['value'], 3)
        st = stat_view(out)
        self.assertEqual(st.value('currentlevel', 'cardio', 'charlucia'), 3)
        self.assertEqual(st.value('numlevelups', 'cardio', 'charlucia'), 4)
        self.assertEqual(st.value('currentlevel', 'cardio', 'charjason'), 1)
        ph = levels._physique(savedit.section(out, levels.SEC))
        self.assertEqual(ph['lucia']['cardio']['points'][1], 0)
        self.assertEqual(ph['jason']['cardio']['points'][1], 12)
        self.assertEqual(levels.apply(out, choice), (out, []))
        self.assertEqual(savedit.section(data, OTHER), savedit.section(out, OTHER))

    def test_level_refusals(self):
        for choice, reason in (({'lucia': {'cardio': 4}}, 'out_of_range'),
                               ({'lucia': {'focus': True}}, 'bad_request')):
            with self.subTest(choice=choice), self.assertRaisesRegex(fl.FeatureError, reason):
                levels.apply(self.fixture(), choice)


class PlayerTests(unittest.TestCase):
    def fixture(self, locked=False):
        sets, outfits, invs = [], [], []
        for who in player.SET_NAME:
            attrs = [50] * 37
            attrs[player.SKILL_SLOTS[0]] = 99
            sets.append({player.K_NAME: hashed(who), player.K_ATTRS: {'$content': 'int_array', '$data': attrs},
                         player.K_PROFILE: -25.0})
            outfits.append({'$key': hashed(player.OUTFIT_KEY[who]), player.K_CACHED: False,
                            player.K_PARTS: [{player.K_ARMOUR: 0.0, player.K_MAX: 0.0,
                                              player.K_PART_FLAG: False} for _ in range(6)]})
            invs.append({player.K_INVENTORY_ID: player.INVENTORY_ID[who],
                         player.K_WARDROBE: {money.K_ITEM: [player.VEST[who]] if who == 'lucia' else []}})
        char = {player.K_SETS: sets, player.K_REL: 52, player.K_REL_CAP: 69, player.K_REL_LOW: 22,
                player.K_REL_LEVEL: 1, player.K_REL_OFF: False, player.K_REL_LOCKED: locked}
        return container([(player.CHAR, wrapped(player.CHAR, char)),
                          (player.LOOKS, wrapped(player.LOOKS, {player.K_OUTFITS: outfits})),
                          (money.SEC_INV, wrapped(money.SEC_INV, {player.K_INVENTORIES: invs})),
                          (OTHER, {'keep': 1})])

    def test_player_raise_only_and_relationship(self):
        data = self.fixture()
        choice = {'lucia': {'meter': 'full', 'skills': 60, 'profile': -40.5, 'vest': True}, 'relationship': 69}
        out, log = player.apply(data, choice)
        self.assertEqual(len(log), 5)
        r = player.read(out)
        self.assertEqual(r['characters'][0]['skills'], [99] + [60] * 7)
        self.assertEqual(r['characters'][0]['meter'], 100)
        self.assertEqual(r['characters'][0]['profile'], -40.5)
        self.assertEqual(r['characters'][0]['vest']['armour'], 150)
        self.assertEqual(r['characters'][1]['meter'], 50)
        self.assertEqual(r['relationship']['value'], 69)
        self.assertEqual(player.apply(out, choice), (out, []))
        self.assertEqual(savedit.section(data, OTHER), savedit.section(out, OTHER))

    def test_player_refusals(self):
        for data, choice, reason in (
            (self.fixture(True), {'relationship': 60}, 'relationship_locked'),
            (self.fixture(), {'relationship': 70}, 'out_of_range'),
            (self.fixture(), {'jason': {'vest': True}}, 'no_vest'),
            (self.fixture(), {'lucia': {'skills': 100}}, 'out_of_range')):
            with self.subTest(choice=choice), self.assertRaisesRegex(fl.FeatureError, reason):
                player.apply(data, choice)


class ChallengeTests(unittest.TestCase):
    def test_completion_updates_only_expected_counters_and_tracker(self):
        sid = challenges.CATEGORIES[0][0]
        cid = next(iter(challenges.KNOWN))
        rows = [('int32', challenges.B_COUNTER, q, 'story000', 0) for q in (0, sid)]
        rows += [('float', 'totalprogressmade', 'challengescompleted', 'story000', 0.0)]
        data = container([(challenges.SEC, challenge_section([
            (sid, [record(cid), record(0x1234)]),
            (challenges.CHEAT_SET, [record(0x2345, param=tracker(challenges.B_COUNTER, sid)),
                                   record(0x3456, param=tracker(challenges.B_COUNTER, sid, 8))]) ])),
                          (fl.STATS, stats(rows)), (OTHER, {'keep': 1})])
        choice = {'challenges': [cid]}
        out, _ = challenges.apply(data, choice)
        r = challenges.read(out)
        self.assertEqual(r['done'], 1)
        self.assertEqual(r['counter']['value'], 1)
        self.assertEqual(r['categories'][0]['counter'], 1)
        obj = json.loads(savedit.section(out, challenges.SEC))[fl.CODE][fl.key(challenges.SEC)]
        rs = obj[challenges.K_SETS][1][challenges.K_LIST]
        self.assertEqual([x[challenges.K_PARAM][challenges.K_SCORE] for x in rs], [1, 8])
        self.assertEqual(challenges.apply(out, choice), (out, []))
        self.assertEqual(savedit.section(data, OTHER), savedit.section(out, OTHER))
        for bad, reason in (({'challenges': [0x2345]}, 'not_editable'),
                            ({'challenges': [0x9999]}, 'unknown_challenge')):
            with self.assertRaisesRegex(fl.FeatureError, reason):
                challenges.apply(data, bad)


class ActivitiesTests(unittest.TestCase):
    def test_meditation_counters_and_tracker(self):
        rows = [('bool', activities.SPOT_BASE, h, 'story000', False) for h in activities.SPOTS]
        rows += [('int32', activities.TOTAL, 0, owner, 0) for owner in
                 ('story000', 'charlucia', 'charjason', 'withpartner')]
        rows += [('int32', 'uniquemeditations', 0, 'story000', 0),
                 ('float', 'totalprogressmade', 'uniquemeditations', 'story000', 0.0),
                 ('float', 'totalprogressmade', 0, 'story000', 0.0)]
        data = container([(challenges.SEC, challenge_section([
            (challenges.CHEAT_SET, [record(0x5ae6671e, param=tracker(activities.TOTAL))])])),
                          (fl.STATS, stats(rows)), (OTHER, {'keep': 1})])
        choice = {'spots': list(activities.SPOTS[:2]), 'character': 'jason'}
        out, _ = activities.apply(data, choice)
        r = activities.read(out)['meditation']
        self.assertEqual(r['done'], 2)
        self.assertEqual(r['counters']['jason'], 2)
        self.assertEqual(r['counters']['lucia'], 0)
        self.assertEqual(r['counters']['total'], 2)
        self.assertTrue(r['counters']['consistent'])
        self.assertTrue(r['percentConsistent'])
        self.assertEqual(r['trackers'][0]['score'], '2')
        self.assertEqual(activities.apply(out, choice), (out, []))
        self.assertEqual(savedit.section(data, OTHER), savedit.section(out, OTHER))
        with self.assertRaisesRegex(fl.FeatureError, 'unknown_spot'):
            activities.apply(data, {'spots': [0]})
