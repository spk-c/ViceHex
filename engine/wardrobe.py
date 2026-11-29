# Copyright (C) 2026 ViceHex contributors. GPL-3.0; see LICENSE.
"""Experimental edits of owned clothing in inactive outfit slots.

Donor import is separate and offline-only. Never invent garment hashes, copy
between protagonists, activate story outfits, or create wardrobe containers.
"""
from collections import Counter
import json
import re

import appearance_editor as a
import consumables as c
import featurelib as fl
import guns as g
import jsonedit as je
import money as m
import itemnames

WARD = g.LISTS[3]
WEAR = fl.key('WearStatusHashes')
COLUMNS = g.MAIN_COLUMNS + (WEAR,)
TYPES = {g.G:'int64_array',g.P:'int_array',g.I:'int_array',g.S:'int_array',g.Q:'int64_array',WEAR:'int_array'}
MASTER = 0x029bbf82
SAFE_FAMILIES = ('tshirt','tanktop','shirt','pants','shorts','shoes','socks','hoodie','sweatshirt')


def _family(h,who):
    name=c.NAMES.get(h,'')
    sex='fr1' if who=='lucia' else 'mr1'
    match=re.fullmatch(r'garment_s01_([a-z0-9]+)_'+sex+r'_\d{3}_\d{3}',name)
    return match[1] if match and match[1].startswith(SAFE_FAMILIES) else None


def _owned(inv,view,who):
    col=inv[WARD]
    if tuple(col)!=COLUMNS or any(col[k].get('$content')!=t for k,t in TYPES.items()):
        raise fl.FeatureError('wardrobe_layout')
    wear=g._column(col[WEAR],False)
    flags=g._column(col[g.F],True)
    qty=m._data(col[g.Q])
    roots=[r for r in view['rows'] if r['list']==1 and r['item']==m.joaat('wardrobe')
           and r['slot']==0x3dabbfa7 and r['parent_guid']==view['root']]
    if len(roots)!=1 or len(wear)!=len(qty) or len(flags)!=len(qty):
        raise fl.FeatureError('wardrobe_layout')
    root=roots[0]['guid']
    counts=Counter(r['item'] for r in view['rows'])
    parents={r['parent_guid'] for r in view['rows']}
    result={}
    for r in view['rows']:
        h=r['item']; i=r['pos']
        if r['list']!=4 or counts[h]!=1 or r['parent_guid']!=root or r['guid'] in parents:
            continue
        family=_family(h,who)
        if not family or qty[i]!=1 or flags[i] is not False or not -2**31<=wear[i]<=0xffffffff:
            continue
        result[h]=dict(r,family=family,wear=wear[i],name=c.NAMES[h])
    return root,result


def _options(look,inv):
    _,invs,views=c._profiles(inv)
    _,rows,mapping=a._rows(look)
    result=[]
    for who,_,n in g.CHARACTERS:
        report=a._report(rows[mapping[who]],who)
        _,owned=_owned(invs[n],views[n],who)
        outfits=rows[mapping[who]][a.SAVED]
        refs=[]
        for oi,o in enumerate(outfits):
            for ki,k in enumerate(o[a.KITS]):
                if set(k)!={a.KIT,a.STATE}:continue
                h=int(a._hash(k[a.KIT]),16)
                if h in owned:
                    refs.append((oi,ki,h,a._hash(k[a.STATE])))
        for oi,ki,h,state in refs:
            o=report['outfits'][oi]
            if o['active'] or o['preferred']:continue
            hashes=[int(k['kit'],16) for k in o['kits']]
            # One clothing entry in this inventory slot. Do not duplicate a kit.
            if hashes.count(h)!=1 or sum(x in owned and owned[x]['slot']==owned[h]['slot'] for x in hashes)!=1:continue
            choices={}
            for oj,_,j,st in refs:
                if oj==oi or j in hashes or st!=state:continue
                if (owned[j]['family'],owned[j]['slot'])!=(owned[h]['family'],owned[h]['slot']):continue
                choices[j]={'id':f'0x{j:08x}','label':itemnames.ITEM_LABELS.get(j,owned[j]['name'])}
            if choices:
                result.append({'character':who,'outfit':o['id'],'kitIndex':ki,'kit':f'0x{h:08x}',
                               'state':state,'label':itemnames.ITEM_LABELS.get(h,owned[h]['name']),
                               'choices':sorted(choices.values(),key=lambda x:x['label'])})
    return result


def options(b):
    try:
        s=fl.Save(b)
        return _options(s.text(a.SEC),s.text(m.SEC_INV))
    except (fl.FeatureError,m.SaveError,ValueError,TypeError,KeyError,IndexError,AttributeError):
        return []


def apply(b,edits):
    if not isinstance(edits,list) or len(edits)>2:raise fl.FeatureError('bad_request')
    if not edits:return b,[]
    try:
        s=fl.Save(b);original=s.text(a.SEC);text=original
        obj,rows,mapping=a._rows(original)
        allowed={(r['character'],r['outfit'],r['kitIndex']):r for r in _options(original,s.text(m.SEC_INV))}
        seen=set();log=[]
        for e in edits:
            if not isinstance(e,dict) or not isinstance(e.get('character'),str) or not isinstance(e.get('outfit'),str) or type(e.get('kitIndex')) is not int:
                raise fl.FeatureError('bad_request')
            who=e['character'];key=(who,e['outfit'],e['kitIndex'])
            if who in seen:raise fl.FeatureError('bad_request')
            seen.add(who)
            r=allowed.get(key)
            if not r or any(e.get(k)!=r[k] for k in ('kit','state')):raise fl.FeatureError('stale_item')
            choice=next((x for x in r['choices'] if x['id']==e.get('newKit')),None)
            if not choice:raise fl.FeatureError('read_only')
            i=mapping[who]
            oi=next(j for j,o in enumerate(rows[i][a.SAVED]) if a._hash(o['$key'])==r['outfit'])
            k=rows[i][a.SAVED][oi][a.KITS][r['kitIndex']]
            path=a.PATH+(i,a.SAVED,oi,a.KITS,r['kitIndex'],a.KIT)
            if isinstance(k[a.KIT],dict):
                path+=('$data',);k[a.KIT]['$data']=choice['id']
            else:k[a.KIT]=choice['id']
            text=je.put(text,path,json.dumps(choice['id']).encode('ascii'))
            log.append({'what':'wardrobe','label':g.NAME[who]+' outfit '+r['outfit'],
                        'from':r['label'],'to':choice['label']})
        if json.loads(text,object_pairs_hook=a._unique)!=obj:raise fl.FeatureError('verify_failed')
        a.read_text(text)
        s.set_text(a.SEC,text);out=s.build()
        if fl.Save(out).text(a.SEC)!=text:raise fl.FeatureError('verify_failed')
        return out,log
    except fl.FeatureError:raise
    except (m.SaveError,ValueError,KeyError,TypeError,IndexError,AttributeError,je.PathError) as e:
        raise fl.FeatureError('wardrobe_layout') from e


def _compatible(target,donor,who):
    if who not in g.NTH:raise fl.FeatureError('bad_request')
    if target.text(MASTER)!=donor.text(MASTER):raise fl.FeatureError('wardrobe_version')
    # Also require both appearance layouts to parse.
    a.read_text(target.text(a.SEC));a.read_text(donor.text(a.SEC))
    n=g.NTH[who]
    obj,invs,views=c._profiles(target.text(m.SEC_INV))
    _,dinvs,dviews=c._profiles(donor.text(m.SEC_INV))
    root,owned=_owned(invs[n],views[n],who)
    _,source=_owned(dinvs[n],dviews[n],who)
    existing={r['item'] for r in views[n]['rows']}
    if len(views[n]['items'])>=g.ITEM_LIMIT-g.ITEM_RESERVE:return obj,invs,views,root,{}
    # A missing garment must have a neutral observed wear status and
    # a sibling of the same family and slot already in the target wardrobe.
    allowed={h:r for h,r in source.items() if h not in existing and r['wear']==0 and
             any((x['family'],x['slot'])==(r['family'],r['slot']) for x in owned.values())}
    return obj,invs,views,root,allowed


def donor_options(target,donor,who):
    _,_,_,_,rows=_compatible(fl.Save(target),fl.Save(donor),who)
    return [{'id':f'{h:08x}','name':r['name'],'slot':f"{r['slot']:08x}"} for h,r in sorted(rows.items())]


def _append(text,path,value):
    start,end=je.find(text,path)
    if text[start:start+1]!=b'[' or text[end-1:end]!=b']':raise fl.FeatureError('wardrobe_layout')
    sep=b',' if json.loads(text[start:end]) else b''
    return text[:end-1]+sep+json.dumps(value,separators=(',',':')).encode('ascii')+text[end-1:]


def import_one(target,donor,who,item):
    """Return a new decrypted save. Never change either source file."""
    if type(item) is not int:raise fl.FeatureError('bad_request')
    s,d=fl.Save(target),fl.Save(donor)
    obj,invs,views,root,allowed=_compatible(s,d,who)
    r=allowed.get(item)
    if not r:raise fl.FeatureError('read_only')
    n=g.NTH[who];inv=invs[n];col=inv[WARD]
    text=s.text(m.SEC_INV)
    base=c.PATH+(n,)
    parents=inv[m.K_PARENTS]['$data']
    if root not in parents:
        text=_append(text,base+(m.K_PARENTS,'$data'),root);parents.append(root)
    # Some non-main GUIDs use the high unsigned range. Follow the
    # established main-list allocator but check collisions across ALL lists.
    used={x['guid'] & (2**64-1) for x in views[n]['rows']}
    main_guids=m._data(inv[m.K_MAIN][m.K_GUID])
    if not main_guids or any(type(x) is not int or not -2**63<=x<2**63 for x in main_guids):
        raise fl.FeatureError('out_of_range')
    guid=max(main_guids)+1
    # Keep the observed signed namespace and refuse crossing its boundary.
    limit=0 if guid<=0 and max(main_guids)<0 else 2**63
    while guid<limit and guid & (2**64-1) in used:guid+=1
    if guid>=limit:raise fl.FeatureError('out_of_range')
    pos=len(col[g.G]['$data'])
    values={g.G:guid,g.P:parents.index(root),g.I:item,g.S:r['slot'],g.Q:1,g.F:False,WEAR:0}
    for k,value in values.items():
        path=base+(WARD,k) if k==g.F else base+(WARD,k,'$data')
        text=_append(text,path,value)
        (col[k] if k==g.F else col[k]['$data']).append(value)
    reg=(pos<<4)|4
    text=_append(text,base+(m.K_ITEMS,'$data'),reg);inv[m.K_ITEMS]['$data'].append(reg)
    actual,_,_=c._profiles(text)
    if actual!=obj:raise fl.FeatureError('verify_failed')
    s.set_text(m.SEC_INV,text);out=s.build()
    if fl.Save(out).text(m.SEC_INV)!=text:raise fl.FeatureError('verify_failed')
    return out
