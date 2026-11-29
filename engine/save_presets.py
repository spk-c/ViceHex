# Copyright (C) 2026 ViceHex contributors. GPL-3.0; see LICENSE.
"""Local, bounded preset planning using existing validated edit paths."""
from collections import Counter
import json

import consumables
import featurelib as fl
import money
import savedit
import vehicle_editor as ve
import weapon_custom as wc
import world

MASTER=0x029bbf82
POLICY_KEYS=('health','armour','ammo','consumables','cash','checking')
DEFAULT_POLICY={'version':1,**{k:True for k in POLICY_KEYS}}
MODES=('weapons','vehicles','inventory','max')


def policy(raw):
    if len(raw)>4096:raise ValueError('Profile too large')
    def unique(pairs):
        obj={}
        for k,v in pairs:
            if k in obj:raise ValueError('Duplicate profile key')
            obj[k]=v
        return obj
    p=json.loads(raw,object_pairs_hook=unique)
    if not isinstance(p,dict) or set(p)!=set(DEFAULT_POLICY) or type(p['version']) is not int or p['version']!=1 or any(type(p[k]) is not bool for k in POLICY_KEYS):
        raise ValueError('Invalid version 1 profile')
    return p


def _rows(rows,key):
    counts=Counter(key(r) for r in rows)
    return {key(r):r for r in rows if counts[key(r)]==1}


def _weapon_plans(a,b,who):
    targets=_rows([w for w in wc.read(a)['weapons'] if w['character']==who],lambda w:w['weaponHash'])
    donors=_rows([w for w in wc.read(b)['weapons'] if w['character']==who],lambda w:w['weaponHash'])
    for h,t in targets.items():
        d=donors.get(h)
        if not d or t['kit']!=d['kit']:continue
        tp=_rows([p for p in t['parts'] if p['equipped']],lambda p:p['slot'])
        dp=_rows([p for p in d['parts'] if p['equipped']],lambda p:p['slot'])
        if len(tp)!=sum(p['equipped'] for p in t['parts']) or len(dp)!=sum(p['equipped'] for p in d['parts']):
            continue
        edits=[];skipped=[]
        for slot in sorted(set(tp)|set(dp)):
            x,y=tp.get(slot),dp.get(slot)
            if x and y and x['id']==y['id']:continue
            e=x.get('edit') if x else None
            if e and y and any(z['id']==y['id'] for z in e['choices']):
                edits.append({k:e[k] for k in ('inv','weaponGuid','kitGuid','guid','slot','value')}|{'newValue':y['id']})
            else:skipped.append(slot)
        if edits and len(edits)<=32:
            yield h,t['weapon']+' — '+str(len(edits))+' component changes',{'weaponCustom':edits},skipped


def _vehicle_plans(a,b):
    def eligible(data):
        rows=ve.read(data)['records']
        counts=Counter(r['id'] for r in rows)
        return _rows([r for r in rows if r.get('model') and r.get('layout') and r['crcValid'] and counts[r['id']]==1],lambda r:r['modelHash'])
    targets,donors=eligible(a),eligible(b)
    for h,t in targets.items():
        d=donors.get(h)
        if not d or t['layout']!=d['layout']:continue
        e={k:t[k] for k in ('row','id','crc')}
        e.update(value=t['plate'],newValue=t['plate'])
        if t['editable'] and d['editable'] and t['plate']!=d['plate']:
            e['newValue']=d['plate']
        if t.get('appearanceEditable') and d.get('appearanceEditable') and t['appearanceCandidate']!=d['appearanceCandidate']:
            e['appearancePreset']=d['appearanceCandidate']
        if e['newValue']!=e['value'] or 'appearancePreset' in e:
            yield h,(t.get('label') or t['model'])+' — plate / RGB candidate',{'vehicles':[e]},['Full vehicle state, model, tuning and unverified fields excluded']


def _inventory_plan(a,b,who):
    n=0 if who=='lucia' else 1
    target=consumables.options(savedit.section(a,money.SEC_INV))
    donor=consumables.options(savedit.section(b,money.SEC_INV))
    d=_rows([r for r in donor if r['inv']==n and not r['missing']],lambda r:(r['id'],r['slot']))
    edits=[]
    for r in target:
        other=d.get((r['id'],r['slot']))
        if r['inv']!=n or not other:continue
        val=other['value']
        if val==r['value'] or not 1<=val<=r['max']:continue
        edits.append({k:r[k] for k in ('inv','idx','id','slot','guid','value')}|{'newValue':val})
    if edits and len(edits)<=128:
        yield 'inventory','Supported consumable quantities',{'inventoryItems':edits},['Unsupported items, tools and ownership not transferred']


def _max_plan(a,p):
    # Recalculate against the current save. Validate every group before
    # proceeding; skip unsupported groups, never lower an existing value.
    out=a;logs=[];skipped=[]
    def apply(name,make):
        nonlocal out
        try:
            edits=make(out)
            if not edits:return
            candidate,log=savedit.apply(out,edits)
            out=candidate;logs.extend(log)
        except (money.SaveError,ValueError,TypeError,KeyError,IndexError,OverflowError):
            skipped.append(name)
    def world_edit(data,key):
        r=world.read(data)
        if key=='health' and r['health']<r['healthMax']:return {'world':{'health':r['healthMax']}}
        if key=='armour' and r['armour']<r['armourMax']:return {'world':{'armour':'full'}}
        return {}
    def ammo(data):
        rows=savedit.ammo(savedit.section(data,money.SEC_INV))
        changes=[{k:r[k] for k in ('inv','idx','value')}|{'newValue':r['full']} for r in rows if not r.get('missing') and r.get('full') and 0<r['value']<r['full']]
        return {'ammo':changes} if changes else {}
    def items(data):
        rows=consumables.options(savedit.section(data,money.SEC_INV))
        edits=[{k:r[k] for k in ('inv','idx','id','slot','guid','value')}|{'newValue':r['max']} for r in rows if not r['missing'] and r['value']<r['max']]
        return {'inventoryItems':edits} if edits else {}
    def funds(data,kind):
        rows=money.scan(data)['items']
        chosen=[r for r in rows if r['kind']==kind and r['inv'] in (0,1) and not any(r.get(k) for k in ('readOnly','emptyAccount','stuck','stacks','foreignBoxes')) and type(r.get('max')) is int and r['value']<r['max']]
        changes=[{k:r[k] for k in ('inv','idx','type','kind','value')}|{'newValue':r['max']} for r in chosen]
        return {'money':changes} if changes else {}
    for key in ('health','armour'):
        if p[key]:apply(key,lambda data,key=key:world_edit(data,key))
    if p['ammo']:apply('ammo',ammo)
    if p['consumables']:apply('consumables',items)
    for key,kind in (('cash','cash'),('checking','bank')):
        if p[key]:apply(key,lambda data,kind=kind:funds(data,kind))
    return out,logs,skipped


def plans(a,b,mode,who):
    if mode not in MODES or who not in ('lucia','jason'):raise ValueError('Invalid preset mode or character')
    if mode=='max':
        out,log,skipped=_max_plan(a,policy(b))
        if out!=a:yield 'max','Max supported existing values',out,log,skipped
        return
    t,d=fl.Save(a),fl.Save(b)
    if t.text(MASTER)!=d.text(MASTER):raise ValueError('Different MasterVersion')
    source=(_weapon_plans(a,b,who) if mode=='weapons' else _vehicle_plans(a,b) if mode=='vehicles' else _inventory_plan(a,b,who))
    for i,(ident,label,edits,skipped) in enumerate(source):
        if i>=32:break
        try:
            out,log=savedit.apply(a,edits)
        except (money.SaveError,ValueError,TypeError,KeyError,IndexError):
            continue
        if out!=a and log:yield ident,label,out,log,skipped
