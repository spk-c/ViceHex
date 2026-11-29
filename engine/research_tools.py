"""ViceHex local research extensions: hypotheses never become verified names automatically."""
import collections
import itertools
import math
from pathlib import Path
import local_analysis as la
import money
import jsonedit

PED=0xe528fe31
LAW=0x138c815f
CHAR=0x22a87829
POS=('$0x7a47cb05','$0xe528fe31','$0x0c928991')
TERMS=('GodMode','Invincible','Invincibility','NeverWanted','NoCops','NoPolice','PoliceIgnore','IgnorePolice','IgnorePlayer','CanBeDamaged','DamageProof','BulletProof','ExplosionProof','FireProof','WantedLevel','MaxWantedLevel','HeatLevel','HeatRequest','LawEnabled','PoliceEnabled','LawDisabled','PoliceDisabled','WantedDisabled','WantedEnabled','DamageEnabled','DamageDisabled','Health','MaxHealth','PlayerModel','ModelHash','IsPlayer','IsAlive','IsDead','IsValid','HasPosition','HasSpawned','PositionValid','SavePosition','IsPositionValid','PedModel','CharacterModel','ModelName','PlayerType','CharacterType')
PRESETS={
    'Health + Armour': {'world':{'health':250,'armour':'full'}},
    'Full Focus (both)': {'world':{'lucia':{'meter':'full'},'jason':{'meter':'full'}}},
    'Skills 99 (experimental)': {'world':{'lucia':{'skills':99},'jason':{'skills':99}}},
    'Daylight 12:00': {'world':{'time':{'hour':12,'minute':0,'second':0}}},
}

def candidates(words=()):
    names=set(words)
    for term in TERMS:
        for prefix in ('','b','f','i','m_','m_b','m_f','m_i','Is','Has','Get','Set','Enable','Disable','Player','Ped','Script','Cheat','bIs','bHas','bEnable','bDisable','m_bIs'):
            for suffix in ('','Flag','Enabled','Disabled','Active','State','SaveData','Override'):
                name=prefix+term+suffix
                names.update((name,name.lower(),name[0].lower()+name[1:],name.upper()))
    result=collections.defaultdict(set)
    for n in names:
        if n:result[money.joaat(n)].add(n)
    return result

def corpus(paths,words=()):
    if not 2<=len(paths)<=12:raise ValueError('Select 2–12 saves')
    data=[la.read(p)[1] for p in paths]
    guesses=candidates(words)
    all_keys=set()
    match=collections.defaultdict(set)
    matrices=[]
    for sections in data:
        current={}
        for h,(_,raw,obj) in sections.items():
            for path,v in la.walk(obj):
                key=path[-1]
                m=la.HASH_KEY.fullmatch(key) if isinstance(key,str) else None
                if m:
                    k=int(m[1],16);all_keys.add(k)
                    if k in guesses and not la.label(k):
                        match[k].add(h)
                if h in (PED,LAW,CHAR,0x765fb4e3,0x930cf081,0xec2a7ce9) and not isinstance(v,(dict,list)):
                    current[(h,path)]=la.small(v)
        matrices.append(current)
    rows=[]
    missing=object()
    for h,path in sorted(set().union(*(m.keys() for m in matrices)),key=str):
        vs=[m.get((h,path),missing) for m in matrices]
        varying=any(type(v)!=type(vs[0]) or v!=vs[0] for v in vs[1:])
        if not varying and h not in (LAW,PED):continue
        rows.append({'section':'%08x'%h,'sectionName':la.savekeys.SECTION_NAMES.get(h),
                     'path':list(path),'label':la.readable(path),'values':[None if v is missing else v for v in vs],
                     'present':[v is not missing for v in vs],'varying':varying})
    # Prioritize actual changes and character/law fields.
    rows.sort(key=lambda r:(not r['varying'],r['section'] not in ('138c815f','e528fe31','22a87829'),r['section'],str(r['path'])))
    return {'files':[Path(p).name for p in paths],'testedNames':sum(map(len,guesses.values())),
            'unknownKeyMatches':[{'hash':'%08x'%k,'guesses':sorted(guesses[k]),'sections':['%08x'%h for h in sorted(hs)],'confidence':'unverified hash match'} for k,hs in sorted(match.items())],
            'unknownKeys':sum(not la.label(k) for k in all_keys),'matrix':rows,
            'sectionEquality':{('%08x'%h):len({la.digest(s[h][1]) if h in s else None for s in data}) for h in (PED,LAW,CHAR)},
            'note':'Array indices may shift. Matches are hypotheses, not confirmed meanings.'}

def positions(path):
    _,sections=la.read(path)
    rows=[]
    for h,(_,raw,obj) in sections.items():
        for p,v in la.walk(obj):
            if isinstance(v,dict) and {'$x','$y','$z'}<=v.keys():
                labels=la.readable(p)
                if h in (PED,CHAR,LAW,0xec2a7ce9,0x5399d3f4,0x765fb4e3) or any('Position' in str(x) for x in labels):
                    rows.append({'section':'%08x'%h,'path':list(p),'label':labels,'xyz':[v[k] for k in ('$x','$y','$z')]})
    return rows

def position_edits(path,x,y,z):
    xyz=[float(v) for v in (x,y,z)]
    if not all(math.isfinite(v) and abs(v)<=100000 for v in xyz):raise ValueError('Invalid coordinates')
    _,sections=la.read(path)
    raw=sections[PED][1]
    result=[]
    for k,v in zip(('$x','$y','$z'),xyz):
        p=list(POS)+( [k])
        old=jsonedit.get(raw,p).decode()
        if not math.isfinite(float(old)):raise ValueError('Invalid source position')
        result.append({'section':'%08x'%PED,'path':p,'value':old,'newValue':v,'label':'Experimental position '+k})
    return {'raw':result}
