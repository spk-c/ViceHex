# Copyright (C) 2026 ViceHex contributors. GPL-3.0; see LICENSE.
"""Character appearance inspection and conservative experimental cleaning.

Do not infer wardrobe ownership, outfit activation or haircut recipes from
stored kit hashes. Only the named dirt/sweat scalars are writable here.
"""
import json
import math
import re
from copy import deepcopy

import featurelib as fl
import jsonedit as je
import money
import player
import itemnames

SEC = player.LOOKS
PATH = (fl.CODE, fl.key(SEC), player.K_OUTFITS)
FIELDS = ('DirtinessSkin', 'Dirtiness', 'SweatScale')
WETNESS = ('WetnessWhole', 'WetnessRain', 'WetnessHair')
RPG = fl.key('RPGData')
SAVED = fl.key('SavedOutfits')
KITS = fl.key('IncludedKits')
KIT = fl.key('KitName')
STATE = fl.key('StateName')
ACTIVE = fl.key('ActiveOutfitSlot')
PREFERRED = fl.key('PreferredActiveOutfitSlot')
CACHED = '$0xcabbe057'
NAMES = {fl.joaat(n): n for n in itemnames.ITEM_NAMES}


def _unique(pairs):
    obj = {}
    for key, value in pairs:
        # The local corpus contains repeated opaque 0x063fa3f2 fields in
        # outfit data. Never address or reserialize these fields; refuse
        # any duplicate of a field used by the inspector/editor.
        if key in obj and key != '$0x063fa3f2':
            raise ValueError('duplicate appearance key')
        obj[key] = value
    return obj


def _hash(value):
    if isinstance(value, dict) and set(value) == {'$data'}:
        value = value['$data']
    if not isinstance(value, str) or not re.fullmatch(r'0x[0-9a-fA-F]{8}', value):
        raise ValueError('appearance hash')
    return value.lower()


def _rows(text):
    obj = json.loads(text, object_pairs_hook=_unique)
    rows = obj
    for k in PATH:
        rows = rows[k]
    if not isinstance(rows, list) or len(rows) != 2:
        raise ValueError('appearance layout')
    ids = {f'0x{v:08x}': k for k, v in player.OUTFIT_KEY.items()}
    mapping = {}
    for i, row in enumerate(rows):
        who = ids.get(_hash(row['$key']))
        if who is None or who in mapping:
            raise ValueError('appearance character')
        mapping[who] = i
    return obj, rows, mapping


def _kit(row):
    h = _hash(row[KIT])
    return {'kit':h, 'state':_hash(row[STATE]), 'name':NAMES.get(int(h,16))}


def _scalar(v, field):
    if field in FIELDS[:2]:
        # Conservative bound around the observed range (not a game maximum).
        return type(v) is int and 0 <= v <= 2047
    return type(v) in (float,int) and math.isfinite(v) and 0 <= v <= 1


def _report(row, who):
    outfits = row[SAVED]
    if not isinstance(outfits,list) or len(outfits)!=31:
        raise ValueError('appearance outfit count')
    active, preferred = _hash(row[ACTIVE]), _hash(row[PREFERRED])
    slots, seen = [], set()
    for outfit in outfits:
        ident = _hash(outfit['$key'])
        kits = outfit[KITS]
        if ident in seen or not isinstance(kits,list) or len(kits)>256:
            raise ValueError('appearance outfit')
        seen.add(ident)
        slots.append({'id':ident,'kits':[_kit(k) for k in kits],
                      'active':ident==active,'preferred':ident==preferred})
    if active not in seen or preferred not in seen:
        raise ValueError('appearance active outfit')
    rpg = row[RPG]
    if not isinstance(rpg,dict):
        raise ValueError('appearance RPG')
    values = {k:rpg.get(fl.key(k)) for k in FIELDS+WETNESS}
    supported = all(_scalar(values[k],k) for k in FIELDS)
    # Display numbers only; malformed values never become editable.
    values = {k:v if type(v) in (int,float) and math.isfinite(v) else None for k,v in values.items()}
    cached = row.get(CACHED,[])
    if not isinstance(cached,list) or len(cached)>256:
        raise ValueError('appearance cache')
    cache = []
    for kit in cached:
        h = _hash(kit[KIT])
        cache.append({'kit':h,'name':NAMES.get(int(h,16)),
                      'category':_hash(kit[fl.key('Category')]),
                      'preset':_hash(kit[fl.key('GarmentPreset')])})
    makeup = _kit(rpg[fl.key('MakeupKit')])
    return {'key':who,'name':player.NAME[who],'active':active,'preferred':preferred,
            'outfits':slots,'cachedKits':cache,'makeup':makeup,'values':values,
            'cleanable':supported and any(values[k]!=0 for k in FIELDS)}


def read_text(text):
    _,rows,mapping = _rows(text)
    return {'characters':[_report(rows[mapping[who]],who) for who,_ in player.CHARACTERS]}


def read(b):
    try:
        return read_text(fl.Save(b).text(SEC))
    except (money.SaveError,fl.FeatureError,ValueError,TypeError,KeyError,IndexError,OverflowError):
        return {'characters':[],'problem':'appearance_layout'}


def apply(b, changes):
    if not isinstance(changes,list) or len(changes)>2:
        raise fl.FeatureError('bad_request')
    if not changes:
        return b,[]
    try:
        save=fl.Save(b)
        original=save.text(SEC)
        obj,rows,mapping=_rows(original)
        expected=deepcopy(obj)
        exp=expected
        for key in PATH:
            exp=exp[key]
        text=original
        logs=[]
        seen=set()
        reports={r['key']:r for r in read_text(original)['characters']}
        for ch in changes:
            if not isinstance(ch,dict) or not isinstance(ch.get('character'),str) or ch.get('clean') is not True:
                raise fl.FeatureError('bad_request')
            who=ch['character']
            if who not in mapping or who in seen:
                raise fl.FeatureError('bad_request')
            seen.add(who)
            r=reports[who]
            if not r['cleanable']:
                raise fl.FeatureError('read_only')
            old=ch.get('values')
            if not isinstance(old,dict) or set(old)!=set(FIELDS) or any(
                not _scalar(old[k],k) or old[k]!=r['values'][k] for k in FIELDS):
                raise fl.FeatureError('stale_item')
            i=mapping[who]
            for k in FIELDS:
                if old[k]==0:
                    continue
                path=PATH+(i,RPG,fl.key(k))
                text=je.put(text,path,b'0.000000' if k=='SweatScale' else b'0')
                exp[i][RPG][fl.key(k)]=0.0 if k=='SweatScale' else 0
                logs.append({'what':'appearance','label':r['name']+' '+k,'from':old[k],'to':0})
        if json.loads(text,object_pairs_hook=_unique)!=expected:
            raise fl.FeatureError('verify_failed')
        reread=read_text(text)
        if any(r['cleanable'] for r in reread['characters'] if r['key'] in seen):
            raise fl.FeatureError('verify_failed')
        save.set_text(SEC,text)
        result=save.build()
        if fl.Save(result).text(SEC)!=text:
            raise fl.FeatureError('verify_failed')
        return result,logs
    except fl.FeatureError:
        raise
    except (money.SaveError,ValueError,TypeError,KeyError,IndexError,OverflowError,je.PathError) as e:
        raise fl.FeatureError('appearance_layout') from e


def compare(before, after):
    """Bounded, read-only character appearance summary; not a haircut recipe."""
    from collections import Counter
    old=read(before)['characters']
    new=read(after)['characters']
    if not old or not new:
        return {'supported':False,'characters':[]}
    result=[]
    for a,b in zip(old,new):
        if a['key']!=b['key']:
            return {'supported':False,'characters':[]}
        def multiset(rows,fields):
            return Counter(tuple(r.get(k) for k in fields) for r in rows)
        def delta(x,y,fields):
            p,q=multiset(x,fields),multiset(y,fields)
            return {'added':[dict(zip(fields,t),count=n) for t,n in sorted((q-p).items())],
                    'removed':[dict(zip(fields,t),count=n) for t,n in sorted((p-q).items())]}
        slots=[]
        byid={r['id']:r for r in b['outfits']}
        if set(byid)!={r['id'] for r in a['outfits']}:
            return {'supported':False,'characters':[]}
        for r in a['outfits']:
            d=delta(r['kits'],byid[r['id']]['kits'],('kit','state'))
            if d['added'] or d['removed']:
                slots.append(dict(d,outfit=r['id']))
        result.append({'character':a['key'],'activeBefore':a['active'],'activeAfter':b['active'],
                       'preferredBefore':a['preferred'],'preferredAfter':b['preferred'],
                       'makeupBefore':a['makeup'],'makeupAfter':b['makeup'],
                       'cachedKits':delta(a['cachedKits'],b['cachedKits'],('kit','category','preset')),
                       'changedOutfits':slots,
                       'values':{k:{'before':a['values'][k],'after':b['values'][k]}
                                 for k in a['values'] if a['values'][k]!=b['values'][k]}})
    return {'supported':True,'characters':result,'note':'Stored hashes only; no hairstyle, beard or makeup semantics inferred.'}
