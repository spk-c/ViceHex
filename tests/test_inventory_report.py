"""Inventory report reads only registered rows and never mutates a save."""
import json
import unittest

from test_ammo_add import section, g, m
import inventory_report


def fixture():
    root=json.loads(section())
    inv=root['$0x7a47cb05']['$0xd3f59a5e'][g.K_INVS][0]
    def add(li,guid,name,qty):
        col=inv[g.LISTS[li-1]]
        row=len(col[g.G]['$data'])
        for key,val in ((g.G,guid),(g.P,0),(g.I,m.joaat(name)),(g.S,1234),(g.Q,qty)):
            col[key]['$data'].append(val)
        col[g.F].append(False)
        inv[m.K_ITEMS]['$data'].append((row<<4)|li)
    add(1,21,'consumable_drink_water_bottle_001',2)
    add(1,22,'tool_slim_jim',1)
    add(4,23,'garment_s01_bootscombat_fr1_001_002',1)
    add(2,24,'unknown_vehicle_fixture',1)
    return json.dumps(root,separators=(',',':')).encode()


class InventoryReportTests(unittest.TestCase):
    def test_registered_categories(self):
        txt=fixture()
        report=inventory_report.read(txt)
        self.assertTrue(report['readOnly'])
        lucia,jason=report['characters']
        self.assertIsNone(lucia['problem'])
        self.assertEqual({k:len(v) for k,v in lucia['categories'].items()},
                         {'consumables':1,'tools':1,'wardrobe':1,'vehicles':1})
        water=lucia['categories']['consumables'][0]
        self.assertEqual(water['quantity'],2)
        self.assertEqual(water['id'],f"{m.joaat('consumable_drink_water_bottle_001'):08x}")
        self.assertTrue(lucia['categories']['vehicles'][0]['label'].startswith('0x'))
        self.assertTrue(all(not v for v in jason['categories'].values()))
        self.assertEqual(txt,fixture())

    def test_damaged_inventory_refused(self):
        root=json.loads(fixture())
        inv=root['$0x7a47cb05']['$0xd3f59a5e'][g.K_INVS][0]
        inv[m.K_ITEMS]['$data'].pop()
        report=inventory_report.read(json.dumps(root,separators=(',',':')).encode())
        self.assertEqual(report['characters'][0]['problem'],'inventory_damaged')
        self.assertTrue(all(not v for v in report['characters'][0]['categories'].values()))
        self.assertIsNone(report['characters'][1]['problem'])
