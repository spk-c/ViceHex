# Copyright (C) 2026 ViceHex contributors. GPL-3.0; see LICENSE.
"""Bounded parser for the two observed vehicle block layouts.

Block semantics are hypotheses unless independently validated. The numeric
part-state table is not a fuel gauge; fueltank is a component name.
"""
import math
import struct

import money

LIGHTS = ('headlight_l', 'headlight_r', 'taillight_l', 'taillight_r', 'taillight_m',
          'brakelight_l', 'brakelight_r', 'indicator_lf', 'indicator_rf',
          'indicator_lr', 'indicator_rr', 'reversinglight_l', 'reversinglight_r')
NAMES = {money.joaat(n): n for n in LIGHTS + ('engine', 'bodyshell', 'fueltank',
         'windscreen', 'boot', 'bonnet', 'bumperf', 'bumperr', 'wingrf', 'exhaust', 'hull', 'console')}
LIGHT_IDS = {money.joaat(n) for n in LIGHTS}


def parse(data):
    """Return {tag: (payload offset, payload bytes)} for a complete known record."""
    if len(data) < 70 or struct.unpack_from('<IIII', data) != (len(data), 0, 10, 1):
        raise ValueError('vehicle header')
    pos = 26
    blocks = {}
    while pos + 12 <= len(data):
        tag, size, flags = struct.unpack_from('<III', data, pos)
        if tag == 0xffffffff:
            if pos + 12 != len(data) or data[-4:] != b'\0'*4:
                raise ValueError('vehicle trailer')
            break
        if tag not in range(1, 10) or tag in blocks or flags != int(tag in (3, 4, 5)):
            raise ValueError('vehicle block')
        start = pos + 12
        if size > len(data) - start - 12:
            raise ValueError('vehicle block length')
        blocks[tag] = (start, data[start:start+size])
        pos = start + size
    else:
        raise ValueError('missing vehicle trailer')
    if tuple(blocks) not in ((1, 7), tuple(range(1, 10))):
        raise ValueError('unknown vehicle layout')
    if len(blocks[7][1]) != 8:
        raise ValueError('plate block')
    parts = blocks[1][1]
    if len(parts) < 4 or 4 + 4*struct.unpack_from('<I',parts)[0] != len(parts):
        raise ValueError('part block count')
    if 8 in blocks:
        part_states(blocks)
        if len(blocks[6][1]) != 12:
            raise ValueError('block 6 length')
    return blocks


def part_states(blocks):
    if 8 not in blocks:
        return []
    start, data = blocks[8]
    if len(data) < 4 or 4 + 8*struct.unpack_from('<I',data)[0] != len(data):
        raise ValueError('part state count')
    rows = []
    seen = set()
    for pos in range(4, len(data), 8):
        h, value = struct.unpack_from('<If', data, pos)
        if h in seen or not math.isfinite(value):
            raise ValueError('duplicate/nonfinite part state')
        seen.add(h)
        rows.append((h, value, start+pos+4))
    return rows


def light_candidates(blocks):
    rows = [(h,v,p) for h,v,p in part_states(blocks) if h in LIGHT_IDS]
    # Require a full-valued reference light in this exact record. Do not
    # infer capacities for other component types, or insert absent entries.
    if not rows or any(not 0 <= v <= 4 for _,v,_ in rows) or not any(v == 4 for _,v,_ in rows):
        return []
    return [(h,v,p) for h,v,p in rows if v < 4]


def inspect(blocks):
    components = blocks[1][1]
    count = struct.unpack_from('<I',components)[0]
    states = [{'hash':f'{h:08x}','name':NAMES.get(h),'value':v}
              for h,v,_ in part_states(blocks)]
    return {'layout':'extended' if 8 in blocks else 'simple',
            'blocks':[{'tag':tag,'bytes':len(data)} for tag,(_,data) in blocks.items()],
            'partCount':count,'componentHashes':[f'{h:08x}' for h in component_hashes(blocks)],'states':states,
            'appearanceCandidate':appearance_candidate(blocks)[1] if appearance_candidate(blocks) else None,
            'lightCandidates':len(light_candidates(blocks)),
            'conditionCandidate':condition_candidate(blocks),
            'normalizedState': (struct.unpack_from('<f',blocks[5][1])[0] if normalized_candidate(blocks) else None)}

# Exact empty state shapes observed together in four extended records.
# They are not yet proven to cover every form of damage.
EMPTY_STATE = {2:bytes(16), 3:bytes(4), 4:bytes(4), 8:bytes(4), 9:bytes(4)}
DAMAGE_NAMES = {'engine','bodyshell','fueltank','windscreen','bonnet','boot',
                'bumperf','bumperr','wingrf','exhaust','hull'} | set(LIGHTS)


def condition_candidate(blocks):
    if 8 not in blocks:
        return False
    return (any(NAMES.get(h) in DAMAGE_NAMES for h,_,_ in part_states(blocks))
            and any(blocks[tag][1] != data for tag,data in EMPTY_STATE.items()))


def normalized_candidate(blocks):
    if 5 not in blocks or len(blocks[5][1]) not in (12, 60, 64, 68):
        return None
    pos,data=blocks[5]
    value=struct.unpack_from('<f',data)[0]
    # Observed normalized scalar, NOT a proven fuel gauge.
    return (pos,value) if math.isfinite(value) and 0 <= value < 1 else None


def reset_condition(data):
    blocks=parse(data)
    if not condition_candidate(blocks):
        raise ValueError('unsupported condition reset')
    result=bytearray(data[:26])
    for tag,(_,payload) in blocks.items():
        payload=EMPTY_STATE.get(tag,payload)
        result+=struct.pack('<III',tag,len(payload),int(tag in (3,4,5)))+payload
    result+=data[-12:]
    struct.pack_into('<I',result,0,len(result))
    actual=parse(result)
    if any(actual[tag][1] != EMPTY_STATE.get(tag,payload) for tag,(_,payload) in blocks.items()):
        raise ValueError('condition verification')
    return bytes(result)

# Tag 6 has two observed formats. Only the marker-bearing 12-byte
# variant contains an RGB-like triplet. Its meaning is not yet known.
# Restrict the experiment to observed triplets, not arbitrary paint IDs.
APPEARANCE_PRESETS = ('1f1e1d', '0d0c0a', '100c08')
APPEARANCE_MARKER = bytes.fromhex('003dc77e94')


def appearance_candidate(blocks):
    if 6 not in blocks:
        return None
    pos,data = blocks[6]
    if len(data) != 12 or data[3:8] != APPEARANCE_MARKER:
        return None
    if data[:3].hex() not in APPEARANCE_PRESETS:
        return None
    scalar = struct.unpack_from('<f',data,8)[0]
    if not math.isfinite(scalar) or not 0 <= scalar <= 1:
        return None
    return pos,data[:3].hex()


def component_hashes(blocks):
    data = blocks[1][1]
    return [h[0] for h in struct.iter_unpack('<I',data[4:])]
