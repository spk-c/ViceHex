# Copyright (C) 2026 ViceHex contributors. GPL-3.0; see LICENSE.
"""Read-only SaveKey associations; no ownership or model edits."""
import guns
import money
import featurelib as fl

SAVE_KEYS = fl.key('SaveKeys')
PRESETS = fl.key('OriginalPresets')


def inspect(text):
    _, inventories = guns._inventories(text)
    result = {}
    for who, name, nth in guns.CHARACTERS:
        try:
            inv = inventories[nth]
            view = guns._view(inv, who)
            col = inv[guns.LISTS[1]]
            keys = money._data(col.get(SAVE_KEYS))
            presets = money._data(col.get(PRESETS))
            rows = [r for r in view['rows'] if r['list'] == 2]
            if len(keys) != len(rows) or any(type(k) is not int for k in keys):
                continue
            for r in rows:
                i = r['pos']
                k = keys[i]
                if not 0 < k <= 0xffffffff:
                    continue
                preset = presets[i] if len(presets) == len(rows) else None
                result.setdefault(k, []).append({
                    'character':name, 'row':i, 'itemHash':f"{r['item']:08x}",
                    'slotHash':f"{r['slot']:08x}",
                    'presetHash':f'{preset:08x}' if type(preset) is int and 0 <= preset <= 0xffffffff else None})
        except (money.SaveError, fl.FeatureError, KeyError, TypeError, IndexError, ValueError):
            continue
    return result
