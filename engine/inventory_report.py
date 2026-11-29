# Copyright (C) 2026 ViceHex contributors. GPL-3.0; see LICENSE.
"""Read-only inventory overview based on observed registered entries.

A recognized name is not proof of an item's capacity or a safe write recipe.
Do not infer that a catalog item is unlocked or usable.
"""
import itemnames
import money
import guns
import savedit

NAMES = {money.joaat(n): n for n in itemnames.ITEM_NAMES}
CATEGORIES = ('consumables', 'tools', 'wardrobe', 'vehicles')


def read(text):
    _, invs = guns._inventories(text)
    result = []
    for who, name, nth in guns.CHARACTERS:
        report = {'key':who,'name':name,'problem':None,
                  'categories':{k:[] for k in CATEGORIES},'itemsFree':None}
        try:
            view = guns._view(invs[nth],who)
        except (savedit.SaveError,KeyError,ValueError,TypeError,IndexError) as e:
            report['problem'] = str(e) if isinstance(e,savedit.SaveError) else 'guns_layout'
            result.append(report)
            continue
        report['itemsFree'] = max(0,guns.ITEM_LIMIT-guns.ITEM_RESERVE-len(view['items']))
        for r in view['rows']:
            h = r['item']
            n = NAMES.get(h,'')
            if r['list']==1 and n.startswith('consumable_'):
                category='consumables'
            elif r['list']==1 and n.startswith('tool_'):
                category='tools'
            elif r['list']==4 and n.startswith('garment_'):
                category='wardrobe'
            elif r['list']==2:
                category='vehicles'
            else:
                continue
            qty = money._data(invs[nth][guns.LISTS[r['list']-1]][money.K_QTY])[r['pos']]
            parent = view['by_guid'].get(r['parent_guid'],{})
            report['categories'][category].append({
                'id':f'{h:08x}','slot':f"{r['slot']:08x}",
                'parent':f"{parent['item']:08x}" if 'item' in parent else None,
                'row':r['pos'],'quantity':qty,
                'label':itemnames.ITEM_LABELS.get(h,n or f'0x{h:08x}'),
                'name':n or None,'model':itemnames.VEHICLE_MODELS.get(h) if category=='vehicles' else None})
        result.append(report)
    return {'characters':result,'readOnly':True}
