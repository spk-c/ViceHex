# Copyright (C) 2026 ViceHex contributors. GPL-3.0; see LICENSE.
"""Experimental consumable quantities and donor-backed inventory additions."""
from copy import deepcopy
import json

import featurelib as fl
import guns
import money
import jsonedit as je
import itemnames

POCKET = {money.joaat('consumable_pocket_'+n+'_001'):cap for n,cap in
          (('bullshark',2),('cigarettes',40),('cigars',3),('pills',4),('vape',3))}
FOOD = {money.joaat(n):2 for n in ('consumable_drink_beer_bottle_lavazas_001',
        'consumable_food_candy_bar_001','consumable_food_chips_quads_001')}
PARACHUTE = money.joaat('tool_parachute_backpack')
POCKET_SLOT, FOOD_SLOT, TOOL_SLOT = 0xdfb35a06,0xd140c7b7,0xc4de1c03
FOOD_PARENT = 0x7b3e590a
PATH = (fl.CODE,fl.key(money.SEC_INV),guns.K_INVS)
NAMES={money.joaat(n):n for n in itemnames.ITEM_NAMES}


def _unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:
            raise ValueError('duplicate inventory key')
        out[k]=v
    return out


def _profiles(text):
    obj=json.loads(text,object_pairs_hook=_unique)
    invs=obj
    for k in PATH:invs=invs[k]
    views={n:guns._view(invs[n],who) for who,_,n in guns.CHARACTERS}
    return obj,invs,views


def _leaf(view,row):
    return not any(x['parent_guid']==row['guid'] for x in view['rows'])


def _kind(view,row):
    h,slot=row['item'],row['slot']
    if row['list']!=1 or not _leaf(view,row):
        return None
    if row['parent_guid']==view['root']:
        if h in POCKET and slot==POCKET_SLOT:return ('pocket',POCKET[h])
        if h==PARACHUTE and slot==TOOL_SLOT:return ('tool',1)
    parent=view['by_guid'].get(row['parent_guid'],{})
    if h in FOOD and slot==FOOD_SLOT and parent.get('item')==FOOD_PARENT:
        return ('food',FOOD[h])
    return None


def _options(text):
    _,invs,views=_profiles(text)
    result=[]
    for n,view in views.items():
        main=invs[n][money.K_MAIN]
        qty=money._data(main[money.K_QTY]);flags=main[money.K_FLAG]
        existing={r['item'] for r in view['rows']}
        for r in view['rows']:
            kind=_kind(view,r)
            if not kind:continue
            category,cap=kind
            idx=r['pos']
            if flags[idx] is not False or type(qty[idx]) is not int or not 1<=qty[idx]<=cap:
                continue
            if sum(x['list']==1 and x['item']==r['item'] and x['slot']==r['slot'] for x in view['rows'])!=1:
                continue
            if category=='tool':continue
            h=r['item']
            result.append({'inv':n,'idx':idx,'id':f'{h:08x}','slot':f"{r['slot']:08x}",
                           'guid':str(r['guid']),'value':qty[idx],'max':cap,'missing':False,
                           'label':itemnames.ITEM_LABELS.get(h,NAMES[h]),'category':category})
        if len(view['items'])>=guns.ITEM_LIMIT-guns.ITEM_RESERVE:continue
        donor=views[1-n];dm=invs[1-n][money.K_MAIN]
        dq=money._data(dm[money.K_QTY]);df=dm[money.K_FLAG]
        for h in (*POCKET,PARACHUTE):
            if h in existing:continue
            rows=[r for r in donor['rows'] if r['item']==h]
            if len(rows)!=1:continue
            r=rows[0];kind=_kind(donor,r)
            if not kind or kind[0] not in ('pocket','tool'):continue
            category,cap=kind;idx=r['pos']
            if df[idx] is not False or type(dq[idx]) is not int or not 1<=dq[idx]<=cap:continue
            result.append({'inv':n,'idx':-h,'id':f'{h:08x}','slot':f"{r['slot']:08x}",
                           'guid':None,'value':0,'max':cap,'missing':True,
                           'label':itemnames.ITEM_LABELS.get(h,NAMES[h]),'category':category})
    return result


def options(text):
    try:return _options(text)
    except (fl.FeatureError,money.SaveError,ValueError,TypeError,KeyError,IndexError):return []


def apply(b,changes):
    if not isinstance(changes,list) or len(changes)>128:
        raise fl.FeatureError('bad_request')
    if not changes:return b,[]
    try:
        save=fl.Save(b)
        original=save.text(money.SEC_INV)
        text=original
        available={(x['inv'],x['idx']):x for x in _options(original)}
        logs=[];seen=set()
        # Apply existing edits before insertions; donor eligibility is checked
        # against the original save, not a row created by this request.
        ordered=[]
        for ch in changes:
            if not isinstance(ch,dict) or any(type(ch.get(k)) is not int for k in ('inv','idx','value','newValue')):
                raise fl.FeatureError('bad_request')
            key=(ch['inv'],ch['idx'])
            if key in seen:raise fl.FeatureError('bad_request')
            seen.add(key)
            row=available.get(key)
            if not row or any(ch.get(k)!=row[k] for k in ('id','slot','guid','value')):
                raise fl.FeatureError('stale_item')
            val=ch['newValue']
            if not (0 if row['missing'] else 1)<=val<=row['max']:
                raise fl.FeatureError('out_of_range')
            if val!=row['value']:ordered.append((row,val))
        for row,val in sorted(ordered,key=lambda x:x[0]['missing']):
            n,idx=row['inv'],row['idx']
            expected,invs,views=_profiles(text)
            target=invs[n];main=target[money.K_MAIN]
            if not row['missing']:
                main[money.K_QTY]['$data'][idx]=val
                text=je.put(text,PATH+(n,money.K_MAIN,money.K_QTY,'$data',idx),str(val).encode())
            else:
                view=views[n]
                if len(view['items'])>=guns.ITEM_LIMIT-guns.ITEM_RESERVE:
                    raise fl.FeatureError('out_of_range')
                v=money._inventory(text,n)
                if not v['used'] or max(v['used'])>=2**63-1:
                    raise fl.FeatureError('out_of_range')
                root=view['root'];parents=target[money.K_PARENTS]['$data']
                if root not in parents:parents.append(root)
                parent=parents.index(root);guid=money._fresh_guid(v);pos=len(v['guid'])
                for k,x in ((money.K_GUID,guid),(money.K_PARENT,parent),(money.K_ITEM,-idx),
                            (money.K_SLOT,int(row['slot'],16)),(money.K_QTY,val)):
                    main[k]['$data'].append(x)
                main[money.K_FLAG].append(False)
                target[money.K_ITEMS]['$data'].append((pos<<4)|1)
                text,parent_idx=money._parent_index(text,n,root)
                text,_,_=money._add_row(text,n,money._inventory(text,n),parent_idx,-idx,int(row['slot'],16),val)
            actual,_,_=_profiles(text)
            if actual!=expected:raise fl.FeatureError('verify_failed')
            logs.append({'what':'inventory_item','label':row['label']+' ('+('Lucia' if n==0 else 'Jason')+')',
                         'from':row['value'],'to':val})
        if not logs:return b,[]
        save.set_text(money.SEC_INV,text)
        result=save.build()
        if fl.Save(result).text(money.SEC_INV)!=text:raise fl.FeatureError('verify_failed')
        return result,logs
    except fl.FeatureError:raise
    except (money.SaveError,ValueError,KeyError,TypeError,IndexError,je.PathError) as e:
        raise fl.FeatureError('inventory_layout') from e
