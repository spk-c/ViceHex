# Copyright (C) 2026 ViceHex contributors. GPL-3.0; see LICENSE.
"""Read-only SaveKey associations and narrowly scoped repair-cost reset."""
import json
from copy import deepcopy
import guns
import money
import featurelib as fl
import jsonedit as je

SAVE_KEYS = fl.key('SaveKeys')
PRESETS = fl.key('OriginalPresets')
COST = fl.key('RepairCosts')
FIELDS = ('ParkingSpots','Owners','Properties','ModShops','VehicleBitSets','LastRadioStations')
# Only observed model/item pairs, not a general model-to-item conversion table.
PAIRS = {'carbonrs':0xa0abd19c,'penumbraff':0x3a96d083,'furia':0x7a068821,'sfb1000':0x0881c14e}
OBSERVED_COSTS = {110,610,825}


def inspect(text, strict=False):
    _, inventories = guns._inventories(text)
    result = {}
    if strict:
        # Non-protagonist inventories exist in real saves. Refuse write
        # support if any of them contains vehicle references.
        for extra in inventories[2:]:
            col = extra.get(guns.LISTS[1])
            if not isinstance(col,dict) or any(money._data(col.get(k)) for k in (money.K_GUID, SAVE_KEYS)):
                raise fl.FeatureError('guns_layout')
    for who, name, nth in guns.CHARACTERS:
        try:
            inv = inventories[nth]
            view = guns._view(inv, who)
            col = inv[guns.LISTS[1]]
            keys = money._data(col.get(SAVE_KEYS))
            presets = money._data(col.get(PRESETS))
            costs = money._data(col.get(COST))
            rows = [r for r in view['rows'] if r['list'] == 2]
            if len(keys) != len(rows) or any(type(k) is not int or not -2**31 <= k <= 0xffffffff for k in keys):
                raise fl.FeatureError('guns_layout')
            if strict and rows:
                for k in (SAVE_KEYS, COST):
                    if len(guns._column(col[k],False))!=len(rows):
                        raise fl.FeatureError('guns_layout')
            for r in rows:
                i = r['pos']
                k = keys[i] & 0xffffffff
                if not k:
                    continue
                preset = presets[i] if len(presets) == len(rows) else None
                cost = costs[i] if len(costs)==len(rows) else None
                entry={'character':name, 'inventory':nth,'row':i, 'itemHash':f"{r['item']:08x}",
                       'slotHash':f"{r['slot']:08x}",
                       'presetHash':f'{preset & 0xffffffff:08x}' if type(preset) is int and -2**31 <= preset <= 0xffffffff else None,
                       'repairCost':cost if type(cost) is int else None}
                for field in FIELDS:
                    vals=money._data(col.get(fl.key(field)))
                    value=vals[i] if len(vals)==len(rows) else None
                    entry[field]=f'{value & 0xffffffff:08x}' if type(value) is int and -2**31 <= value <= 0xffffffff else None
                result.setdefault(k, []).append(entry)
        except (money.SaveError, fl.FeatureError, KeyError, TypeError, IndexError, ValueError):
            if strict:
                raise
            continue
    return result


def eligible(links, model):
    return (len(links)==1 and model in PAIRS and
            int(links[0]['itemHash'],16)==PAIRS[model] and
            links[0]['repairCost'] in OBSERVED_COSTS)


def reset_cost(text, ident, model, old):
    links=inspect(text,strict=True).get(ident,[])
    if not eligible(links,model):
        raise fl.FeatureError('read_only')
    link=links[0]
    if type(old) is not int or old!=link['repairCost']:
        raise fl.FeatureError('stale_item')
    path=(fl.CODE,fl.key(money.SEC_INV),guns.K_INVS,link['inventory'],guns.LISTS[1],COST,'$data',link['row'])
    expected=json.loads(text)
    node=expected
    for key in path[:-1]:
        node=node[key]
    node[path[-1]]=0
    updated=je.put(text,path,b'0')
    if json.loads(updated)!=expected:
        raise fl.FeatureError('verify_failed')
    check=inspect(updated,strict=True).get(ident,[])
    if len(check)!=1 or check[0]!=dict(link,repairCost=0):
        raise fl.FeatureError('verify_failed')
    return updated
