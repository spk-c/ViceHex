# Copyright (C) 2026 ViceHex contributors. GPL-3.0; see LICENSE.
"""Experimental save-position relocation and read-only heat inspection."""
import json
import math
from copy import deepcopy
import featurelib as fl
import money
import jsonedit as je
import world
import player

PED_PATH = tuple(world._code(world.PED))
SPAWN_PATH = tuple(world._spawn())
POS = fl.key('Position')
LAST = fl.key('LastSavePosition')
AXES = ('$x','$y','$z')
PED_CHAR = '$0x4e97df33'
SPAWN_CHAR = fl.key('LastPlayerCharacter')
CARRY = fl.key('CarriableEntrySaveData')
FACTIONS = 0xfdc1a7e8
LAW = 0x138c815f


def _unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:
            raise ValueError('duplicate position key')
        out[k]=v
    return out


def _at(obj,path):
    for k in path:
        obj=obj[k]
    return obj


def _vec(obj):
    if not isinstance(obj,dict) or set(obj)!=set(AXES):
        raise ValueError('position layout')
    values=[obj[k] for k in AXES]
    if any(type(x) not in (int,float) or not math.isfinite(x) or abs(x)>20000 for x in values):
        raise ValueError('position bounds')
    return values


def _profile(save):
    ped=json.loads(save.text(world.PED),object_pairs_hook=_unique)
    spawn=json.loads(save.text(world.SPAWN),object_pairs_hook=_unique)
    p,s=_at(ped,PED_PATH),_at(spawn,SPAWN_PATH)
    a,b=_vec(p[POS]),_vec(s[LAST])
    ids=[p[PED_CHAR],s[SPAWN_CHAR]]
    if any(type(i) is not int or not -2**31<=i<=0xffffffff for i in ids):
        raise ValueError('character hash')
    who=next((k for k,v in player.OUTFIT_KEY.items() if v==ids[0]&0xffffffff),None)
    carry=_at(spawn,SPAWN_PATH[:-1])[CARRY]
    clear_carry=(isinstance(carry,list) and len(carry)==1 and
                 carry[0]=={fl.key('PropModelHash'):0,fl.key('AttachmentSlotHash'):0})
    distance=math.dist(a,b)
    # No claim that these flags establish free roam. Require the exact
    # observed flag profile and matching character, plus close positions.
    eligible=(who is not None and ids[0]&0xffffffff==ids[1]&0xffffffff
              and p.get('$0x2b1468f0') is True and s.get('$0x6bc7b5af') is False
              and clear_carry and distance<=3)
    return ped,spawn,{'character':who,'ped':a,'spawn':b,'distance':distance,
                      'editable':eligible}


def _heat(save):
    result={'factionEntries':None,'lawRequests':None,'lawNonzero':None}
    try:
        obj=json.loads(save.text(FACTIONS))
        rows=_at(obj,(fl.CODE,fl.key(FACTIONS),fl.key('Data'),fl.key('EntityHeat')))
        if isinstance(rows,list):
            result['factionEntries']=len(rows)
    except (money.SaveError,fl.FeatureError,ValueError,TypeError,KeyError):
        pass
    try:
        obj=json.loads(save.text(LAW))
        data=_at(obj,(world.SCRIPT,fl.key(LAW),fl.key(0x45a134ec)))
        requests=data[fl.key('HeatRequestSaveData')]
        if isinstance(requests,list):
            result['lawRequests']=len(requests)
            result['lawNonzero']=sum(isinstance(r,dict) and any(
                isinstance(v,dict) and v.get('$data') not in ('0x00000000',None)
                for v in r.values()) for r in requests)
    except (money.SaveError,fl.FeatureError,ValueError,TypeError,KeyError):
        pass
    return result


def read(b):
    try:
        save=fl.Save(b)
        heat=_heat(save)
        try:
            _,_,position=_profile(save)
        except (money.SaveError,fl.FeatureError,ValueError,TypeError,KeyError,OverflowError):
            position=None
        return {'position':position,'heat':heat}
    except (money.SaveError,fl.FeatureError,ValueError,TypeError,KeyError):
        return {'position':None,'heat':{}}


def apply(b,edit):
    if not isinstance(edit,dict) or set(edit)!={'character','ped','spawn','target'}:
        raise fl.FeatureError('bad_request')
    try:
        save=fl.Save(b)
        ped,spawn,profile=_profile(save)
        if not profile['editable']:
            raise fl.FeatureError('read_only')
        for k in ('ped','spawn','target'):
            val=edit[k]
            if not isinstance(val,list) or len(val)!=3 or any(
                type(x) not in (int,float) or not math.isfinite(x) or abs(x)>20000 for x in val):
                raise fl.FeatureError('bad_value')
        if any(edit[k]!=profile[k] for k in ('character','ped','spawn')):
            raise fl.FeatureError('stale_item')
        target=[round(x,6) for x in edit['target']]
        if target==profile['spawn']:
            return b,[]
        # Bound coordinates conservatively, not a map or terrain guarantee.
        # Maintain the observed relative ped/spawn offset.
        new_ped=[round(x+y-z,6) for x,y,z in zip(target,profile['ped'],profile['spawn'])]
        if any(abs(x)>20000 for x in new_ped):
            raise fl.FeatureError('out_of_range')
        for sec,obj,path,values in ((world.PED,ped,PED_PATH+(POS,),new_ped),
                                    (world.SPAWN,spawn,SPAWN_PATH+(LAST,),target)):
            original=save.text(sec)
            text=original
            expected=deepcopy(obj)
            for k,value in zip(AXES,values):
                text=je.put(text,path+(k,),je.fmt_float(value))
                _at(expected,path)[k]=value
            if json.loads(text,object_pairs_hook=_unique)!=expected:
                raise fl.FeatureError('verify_failed')
            save.set_text(sec,text)
        result=save.build()
        reread=read(result)['position']
        if not reread or reread['ped']!=new_ped or reread['spawn']!=target or reread['character']!=profile['character']:
            raise fl.FeatureError('verify_failed')
        return result,[{'what':'world','label':'Experimental save position',
                        'from':str(profile['spawn']),'to':str(target)}]
    except fl.FeatureError:
        raise
    except (money.SaveError,ValueError,TypeError,KeyError,OverflowError,je.PathError) as e:
        raise fl.FeatureError('position_layout') from e
