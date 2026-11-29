# Copyright (C) 2026 ViceHex contributors. GPL-3.0; see LICENSE.
"""Vehicle record inspection and narrowly scoped experimental plate edits.

Outer CRC32 and complete block framing are verified before writes.
Plates and explicitly experimental condition/state resets are supported.
"""
import json
import re
import struct
import zlib
from collections import Counter
from copy import deepcopy

import featurelib as fl
import itemnames
import jsonedit as je
import money
import vehicles_compendium
import vehicle_blocks as vb

SEC = 0x7e56d644
PATH = (fl.CODE, fl.key(SEC), fl.key('vehicles'))
ID, VERSION, CRC, BYTES = (fl.key(k) for k in ('id', 'version', 'crc', 'bytes'))
MARKER = struct.pack('<III', 7, 8, 0)
PLATE = re.compile(rb'[A-Z0-9 ]{8}')
OLD_PLATE = re.compile(rb'[A-Z0-9 ]{7}[A-Z0-9 \x00]')
MODELS = {money.joaat(n): n for n in set(vehicles_compendium.PAGE_OF) | set(itemnames.VEHICLE_MODELS.values())}
LABELS = {model: itemnames.ITEM_LABELS.get(h, model) for h, model in itemnames.VEHICLE_MODELS.items()}
MAX_RECORD = 1024 * 1024


def _unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError('duplicate key')
        out[key] = value
    return out


def _records(text):
    obj = json.loads(text, object_pairs_hook=_unique)
    rows = obj
    for key in PATH:
        rows = rows[key]
    if not isinstance(rows, list) or len(rows) > 4096:
        raise ValueError('vehicle layout')
    return obj, rows


def _uint(v):
    return type(v) is int and 0 <= v <= 0xffffffff


def _payload(row):
    if (not isinstance(row, dict) or set(row) != {ID, VERSION, CRC, BYTES}
            or not all(_uint(row[k]) for k in (ID, VERSION, CRC))
            or row[VERSION] != 1):
        return None
    data = row[BYTES]
    if (not isinstance(data, dict) or set(data) != {'$content', '$data'}
            or data['$content'] != 'char_array' or not isinstance(data['$data'], list)
            or not 44 <= len(data['$data']) <= MAX_RECORD
            or any(type(v) is not int or not 0 <= v <= 255 for v in data['$data'])):
        return None
    return bytes(data['$data'])


def _header(data):
    return len(data) >= 70 and struct.unpack_from('<IIII', data) == (len(data), 0, 10, 1)


def _plate(data):
    if not _header(data):
        return None
    hits = [m.end() for m in re.finditer(re.escape(MARKER), data)]
    if len(hits) != 1:
        return None
    pos = hits[0]
    value = data[pos:pos+8]
    if not OLD_PLATE.fullmatch(value) or not any(65 <= c <= 90 for c in value):
        return None
    return pos, value


def _simple(data, pos):
    return (_header(data) and pos == len(data)-20
            and struct.unpack_from('<I', data, 30)[0] == len(data)-70
            and data[pos+8:pos+12] == b'\xff'*4
            and data[-4:] == b'\0'*4)


def read_text(text):
    _, rows = _records(text)
    counts = Counter(r.get(ID) for r in rows if isinstance(r, dict) and _uint(r.get(ID)))
    out = []
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            continue
        data = _payload(row)
        ident = row.get(ID)
        crc = row.get(CRC)
        entry = {'row': i, 'id': f'{ident:08x}' if _uint(ident) else None,
                 'version': row.get(VERSION) if _uint(row.get(VERSION)) else None,
                 'bytes': len(data) if data is not None else None,
                 'crc': f'{crc:08x}' if _uint(crc) else None, 'crcValid': False,
                 'model': None, 'modelHash': None, 'plate': None, 'editable': False}
        if data is not None:
            entry['crcValid'] = zlib.crc32(data) == crc
            if _header(data):
                model = struct.unpack_from('<I', data, 20)[0]
                entry.update(modelHash=f'{model:08x}', model=MODELS.get(model))
                entry['label'] = LABELS.get(entry['model'], entry['model'])
            try:
                blocks = vb.parse(data)
            except ValueError:
                blocks = None
            if blocks is not None and entry['crcValid']:
                entry.update(vb.inspect(blocks))
                entry['repairable'] = counts[ident] == 1 and bool(entry['lightCandidates'])
                entry['conditionResettable'] = counts[ident] == 1 and bool(entry['model']) and entry['conditionCandidate']
                entry['normalizedResettable'] = counts[ident] == 1 and bool(entry['model']) and entry['normalizedState'] is not None
                entry['appearanceEditable'] = counts[ident] == 1 and bool(entry['model']) and entry['appearanceCandidate'] is not None
                entry['appearancePresets'] = list(vb.APPEARANCE_PRESETS) if entry['appearanceEditable'] else []
            plate = _plate(data)
            if plate is not None:
                pos, value = plate
                entry['plate'] = value.decode('ascii').rstrip(' \x00')
                entry['editable'] = (entry['crcValid'] and counts[ident] == 1
                                     and blocks is not None and blocks[7][0] == pos
                                     and PLATE.fullmatch(value) is not None)
        out.append(entry)
    return {'records': out, 'risk': 'experimental'}


def read(b):
    try:
        save = fl.Save(b)
        report = read_text(save.text(SEC))
        try:
            import vehicle_links
            inv = save.text(money.SEC_INV)
            links = vehicle_links.inspect(inv)
            try:
                strict_links = vehicle_links.inspect(inv, strict=True)
            except (money.SaveError, fl.FeatureError, ValueError, KeyError, TypeError, IndexError):
                strict_links = {}
            report['inventoryLinksAvailable'] = True
        except (money.SaveError, fl.FeatureError, ValueError, KeyError, TypeError, IndexError):
            links = {}
            strict_links = {}
            report['inventoryLinksAvailable'] = False
        from vehicle_links import eligible
        counts = Counter(r['id'] for r in report['records'])
        for row in report['records']:
            ident = int(row['id'],16) if row['id'] else None
            row['inventoryLinks'] = links.get(ident, [])
            row['costResettable'] = bool(row['crcValid'] and row.get('layout') and counts[row['id']]==1
                                         and eligible(strict_links.get(ident, []), row['model']))
        return report
    except (money.SaveError, ValueError, KeyError, TypeError, IndexError, struct.error):
        return {'records': [], 'problem': 'vehicle_layout'}


def apply(b, changes):
    if not isinstance(changes, list) or len(changes) > 128:
        raise fl.FeatureError('bad_request')
    if not changes:
        return b, []
    try:
        save = fl.Save(b)
        original = save.text(SEC)
        obj, rows = _records(original)
        info = {r['row']: r for r in read_text(original)['records']}
        expected = deepcopy(obj)
        expected_rows = expected
        for key in PATH:
            expected_rows = expected_rows[key]
        text = original
        inv_text = None
        log = []
        seen = set()
        for change in changes:
            if not isinstance(change, dict) or type(change.get('row')) is not int:
                raise fl.FeatureError('bad_request')
            i = change['row']
            if i in seen:
                raise fl.FeatureError('bad_request')
            seen.add(i)
            row = info.get(i)
            if not row or any(change.get(k) != row[k] for k in ('id', 'crc')) or change.get('value') != row['plate']:
                raise fl.FeatureError('stale_item')
            repair = change.get('repairLights', False)
            condition = change.get('resetCondition', False)
            normalized = change.get('resetNormalized', False)
            appearance = change.get('appearancePreset')
            cost = change.get('resetRepairCost', False)
            if appearance is not None and (not isinstance(appearance, str) or appearance not in vb.APPEARANCE_PRESETS):
                raise fl.FeatureError('bad_value')
            if appearance is not None and not row.get('appearanceEditable'):
                raise fl.FeatureError('read_only')
            if appearance == row.get('appearanceCandidate'):
                appearance = None
            if any(type(x) is not bool for x in (repair, condition, normalized, cost)) or sum((repair, condition, normalized, cost, appearance is not None)) > 1:
                raise fl.FeatureError('bad_request')
            if condition and not row.get('conditionResettable') or normalized and not row.get('normalizedResettable'):
                raise fl.FeatureError('read_only')
            reset = repair or condition or normalized or cost or appearance is not None
            new = change.get('newValue')
            if not row['editable'] and not (reset and new == row['plate']):
                raise fl.FeatureError('read_only')
            if repair and not row.get('repairable'):
                raise fl.FeatureError('read_only')
            if new != row['plate'] and (not isinstance(new, str) or not re.fullmatch(r'[A-Z0-9 ]{1,8}', new) or not re.search(r'[A-Z]', new)):
                raise fl.FeatureError('bad_value')
            if isinstance(new, str):
                new = new.rstrip(' ')
            if new == row['plate'] and not reset:
                continue
            if not row['crcValid'] or not row.get('layout'):
                raise fl.FeatureError('read_only')
            data = _payload(rows[i])
            blocks = vb.parse(data)
            edited = bytearray(data)
            name = row.get('label') or row['id']
            if new != row['plate']:
                pos = blocks[7][0]
                edited[pos:pos+8] = new.ljust(8).encode('ascii')
                log.append({'what': 'vehicle', 'label': 'License plate (' + name + ')',
                            'from': row['plate'], 'to': new})
            if repair:
                for h, old, pos in vb.light_candidates(blocks):
                    struct.pack_into('<f', edited, pos, 4.0)
                    log.append({'what': 'vehicle', 'label': vb.NAMES[h] + ' (' + name + ')',
                                'from': old, 'to': 4.0})
            if condition:
                edited = bytearray(vb.reset_condition(bytes(edited)))
                log.append({'what':'vehicle','label':'Experimental condition reset ('+name+')',
                            'from':'stored state blocks','to':'observed empty profile'})
            if normalized:
                pos, old = vb.normalized_candidate(blocks)
                struct.pack_into('<f', edited, pos, 1.0)
                log.append({'what':'vehicle','label':'Block 5 normalized state (fuel candidate) ('+name+')',
                            'from':old,'to':1.0})
            if appearance is not None:
                pos, old = vb.appearance_candidate(blocks)
                edited[pos:pos+3] = bytes.fromhex(appearance)
                log.append({'what':'vehicle','label':'Experimental RGB-like field ('+name+')',
                            'from':old,'to':appearance})
            if cost:
                import vehicle_links
                if sum(r['id']==row['id'] for r in info.values()) != 1:
                    raise fl.FeatureError('read_only')
                if inv_text is None:
                    inv_text = save.text(money.SEC_INV)
                old = change.get('repairCostValue')
                inv_text = vehicle_links.reset_cost(inv_text, int(row['id'],16), row['model'], old)
                log.append({'what':'vehicle','label':'Experimental repair cost reset ('+name+')',
                            'from':old,'to':0})
            if bytes(edited)==data:
                continue
            crc = zlib.crc32(edited)
            # The condition reset can change the payload length. Preserve the
            # surrounding JSON exactly; replace only this array and its CRC.
            if len(data) != len(edited):
                text = je.put(text, PATH + (i, BYTES, '$data'),
                              json.dumps(list(edited), separators=(',', ':')).encode('ascii'))
            else:
                for pos, (before, after) in enumerate(zip(data, edited)):
                    if before != after:
                        text = je.put(text, PATH + (i, BYTES, '$data', pos), str(after).encode('ascii'))
            text = je.put(text, PATH + (i, CRC), str(crc).encode('ascii'))
            expected_rows[i][BYTES]['$data'] = list(edited)
            expected_rows[i][CRC] = crc
        if not log:
            return b, []
        actual, _ = _records(text)
        if actual != expected:
            raise fl.FeatureError('verify_failed')
        reread = {r['row']: r for r in read_text(text)['records']}
        if any(not reread[i]['crcValid'] or not reread[i].get('layout') for i in seen):
            raise fl.FeatureError('verify_failed')
        save.set_text(SEC, text)
        if inv_text is not None:
            save.set_text(money.SEC_INV, inv_text)
        result = save.build()
        check = fl.Save(result)
        if check.text(SEC) != text or (inv_text is not None and check.text(money.SEC_INV) != inv_text):
            raise fl.FeatureError('verify_failed')
        return result, log
    except fl.FeatureError:
        raise
    except (money.SaveError, ValueError, KeyError, TypeError, IndexError, struct.error, je.PathError) as e:
        raise fl.FeatureError('vehicle_layout') from e
