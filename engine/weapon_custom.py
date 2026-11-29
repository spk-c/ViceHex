# Copyright (C) 2026 ViceHex contributors. GPL-3.0; see LICENSE.
"""Experimental customization of fictional story-save weapon kits.

Named alternatives observed under the exact same weapon model, kit and slot
in the local decoded corpus. No arbitrary hashes or new inventory rows.
"""
from collections import Counter, defaultdict
import json
import re
import consumables as c
import guns as g
import money as m
import featurelib as fl
import jsonedit as je
import itemnames

# (weapon family, observed slot, named part suffixes)
VARIANTS = (
    ('pistol_polymer', 0xd1a2baf4, ('mag_regular_01','mag_plus_01')),
    ('pistol_polymer', 0xa22589b9, ('sight_regular_01','sight_improved_01')),
    ('pistol_polymer', 0xcfe1986b, ('frame_regular_01','frame_regular_02')),
    ('pistol_polymer', 0xac2fa8cb, ('slide_regular_01','slide_regular_02')),
    ('shotgun_pumpaction', 0x7bed779f, ('sight_regular_01','sight_improved_01')),
    ('shotgun_pumpaction', 0xf54b0e11, ('forend_regular_01','forend_regular_02')),
    ('autorifle_carbine', 0x8b1087b1, ('bolt_regular_01','bolt_regular_02')),
    ('autorifle_carbine', 0xa6768e58, ('stock_regular_01','stock_tube_01')),
    ('autorifle_carbine', 0x19164e97, ('pgrip_regular_01','pgrip_regular_02')),
    ('autorifle_assault', 0xa06e8236, ('mag_regular_01','mag_long_02')),
    ('autorifle_assault', 0xe235ac22, ('hguard_regular_01','hguard_regular_02')),
    ('autorifle_special', 0xff1a8f7c, ('mag_regular_01','mag_regular_02','mag_long_01')),
    ('autorifle_special', 0xeb26e538, ('muzzle_bespoke_01','muzzle_suppressor_02')),
    ('pistol_service', 0xc2ecd281, ('sight_regular_01','sight_improved_01')),
    ('smg_compact', 0x019d465d, ('stock_regular_01','stock_heavy_01')),
)
CATALOG = {
    (m.joaat('weaponspec_'+family+'_default'),m.joaat('weaponkit_'+family+'_001'),slot):
    {m.joaat('weaponmod_'+family+'_'+suffix):suffix for suffix in suffixes}
    for family,slot,suffixes in VARIANTS
}
def _name(h):
    return itemnames.ITEM_LABELS.get(h,c.NAMES.get(h,f'0x{h:08x}'))

def _hex(h):
    return f'{h:08x}'

def _scan(text):
    obj,invs,views=c._profiles(text)
    result=[]
    for who,name,n in g.CHARACTERS:
        v=views[n];main=invs[n][m.K_MAIN];weapons=invs[n][g.K_WEAPONS]
        qty=m._data(main[g.Q]);flags=main[g.F]
        children=defaultdict(list)
        for row in v['rows']:children[row['parent_guid']].append(row)
        counts=Counter(r['item'] for r in v['rows'] if r['list']==3)
        for w in v['rows']:
            if w['list']!=3 or w['parent_guid']!=v['container'] or w['slot']!=g.OWNED_SLOT:
                continue
            kits=children[w['guid']]
            if len(kits)!=1 or kits[0]['list']!=1:continue
            k=kits[0];ki=k['pos']
            kn=c.NAMES.get(k['item'],'')
            if not kn.startswith('weaponkit_') or qty[ki]!=1 or flags[ki] is not True:continue
            mods=children[k['guid']]
            if any(r['list']!=1 for r in mods):continue
            slots=defaultdict(list)
            for mod in mods:slots[mod['slot']].append(mod)
            parts=[]
            for slot,rs in sorted(slots.items()):
                choices=CATALOG.get((w['item'],k['item'],slot),{})
                eligible=(counts[w['item']]==1 and all(qty[r['pos']]==1 and not children[r['guid']] for r in rs)
                          and len({r['item'] for r in rs})==len(rs)
                          and all(r['item'] in choices for r in rs))
                equipped=[r for r in rs if flags[r['pos']] is True]
                if len(equipped)!=1:eligible=False
                for r in rs:
                    part={'id':_hex(r['item']),'name':_name(r['item']),'slot':_hex(slot),
                          'equipped':flags[r['pos']]}
                    if eligible and r==equipped[0]:
                        # Existing alternatives: switch the two flags. A single
                        # row can be replaced only by an exact observed named variant.
                        offered=[(x['item'],'equip') for x in rs if x!=r]
                        if len(rs)==1:
                            offered=[(h,'replace') for h in choices if h!=r['item']]
                        part['edit']={'inv':n,'weaponGuid':str(w['guid']),'kitGuid':str(k['guid']),
                                      'guid':str(r['guid']),'slot':_hex(slot),'value':_hex(r['item']),
                                      'choices':[{'id':_hex(h),'label':choices[h].replace('_',' '),'mode':mode} for h,mode in offered]}
                    parts.append(part)
            result.append({'character':who,'name':name,'weapon':_name(w['item']),
                           'weaponHash':_hex(w['item']),'guid':str(w['guid']),
                           'kit':kn,'parts':parts})
    return obj,invs,views,result

def read(b):
    try:return {'weapons':_scan(fl.Save(b).text(m.SEC_INV))[3]}
    except (m.SaveError,fl.FeatureError,ValueError,TypeError,KeyError,IndexError):
        return {'weapons':[],'problem':'weapon_layout'}

def apply(b,edits):
    if not isinstance(edits,list) or len(edits)>32:raise fl.FeatureError('bad_request')
    if not edits:return b,[]
    try:
        save=fl.Save(b);original=save.text(m.SEC_INV);text=original
        expected,invs,views,report=_scan(text)
        options={(e['inv'],e['weaponGuid'],e['slot']):e for w in report for p in w['parts'] if (e:=p.get('edit'))}
        seen=set();logs=[]
        for ch in edits:
            if not isinstance(ch,dict) or type(ch.get('inv')) is not int or any(not isinstance(ch.get(k),str) for k in ('weaponGuid','kitGuid','guid','slot','value','newValue')):
                raise fl.FeatureError('bad_request')
            key=(ch['inv'],ch['weaponGuid'],ch['slot'])
            if key in seen:raise fl.FeatureError('bad_request')
            seen.add(key)
            e=options.get(key)
            if not e or any(ch[k]!=e[k] for k in ('kitGuid','guid','value')):raise fl.FeatureError('stale_item')
            choice=next((x for x in e['choices'] if x['id']==ch['newValue']),None)
            if not choice:raise fl.FeatureError('read_only')
            n=e['inv'];v=views[n];main=invs[n][m.K_MAIN]
            row=v['by_guid'][int(e['guid'])];i=row['pos'];h=int(choice['id'],16)
            base=c.PATH+(n,m.K_MAIN)
            if choice['mode']=='replace':
                # Match original signed/unsigned item representation.
                old=main[g.I]['$data'][i]
                value=h-2**32 if old<0 and h>=2**31 else h
                text=je.put(text,base+(g.I,'$data',i),str(value).encode())
                main[g.I]['$data'][i]=value
            else:
                target=next(r for r in v['rows'] if r['list']==1 and r['parent_guid']==int(e['kitGuid']) and r['slot']==int(e['slot'],16) and r['item']==h)
                j=target['pos']
                for idx,val in ((i,False),(j,True)):
                    text=je.put(text,base+(g.F,idx),b'true' if val else b'false')
                    main[g.F][idx]=val
            logs.append({'what':'weapon_custom','label':g.NAME['lucia' if n==0 else 'jason']+' · '+_name(int(e['value'],16)),
                         'from':_name(int(e['value'],16)),'to':_name(h)})
        actual,_,_,_=_scan(text)
        if actual!=expected:raise fl.FeatureError('verify_failed')
        save.set_text(m.SEC_INV,text);out=save.build()
        if fl.Save(out).text(m.SEC_INV)!=text:raise fl.FeatureError('verify_failed')
        return out,logs
    except fl.FeatureError:raise
    except (m.SaveError,ValueError,TypeError,KeyError,IndexError,StopIteration,je.PathError) as e:
        raise fl.FeatureError('weapon_layout') from e
