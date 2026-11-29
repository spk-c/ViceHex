"""Read-only ScriptLaw research for decrypted GTA VI story saves."""
import argparse
import collections
import json
from pathlib import Path
import local_analysis as la
import hash_database as hd
import money

LAW=0x138c815f
TARGETS={0xcdcc399f,0x9e9b78e2,0x67829226,0xd24a83ea,0x82d61771,0xcb4d2fd6,0x2b1468f0}
WORDS=('PrecinctName','Precinct','PolicePrecinct','PrecinctSaveData','PolicePrecinctSaveData','PrecinctHeatSaveData','HeatPrecinctSaveData','HeatSaveData','HeatRequestSaveData','GameShapeName','ThresholdId','HeatLevel','HeatValue','HeatRequest','HeatThreshold','HeatThresholdId','LawRegion','LawRegionName','LawRegionSaveData','PoliceRegion','RegionName','RegionId','ZoneName','DistrictName','DispatchName','LawSaveData','WantedSaveData','WantedLevel','WantedLevelSaveData','HeatRegionSaveData','HeatRegionName','HeatAreaSaveData','HeatAreaName','HeatZoneName','HeatZoneSaveData','LawDistrictSaveData','HeatRequestId','HeatRequestKey','HeatRequestName','HeatDecay','HeatDecayTime','HeatState','HeatStateSaveData','HeatData','HeatMapSaveData','HeatMap','ActiveHeatRequests','HeatRequests','HeatRequestsSaveData','HeatOverrides','HeatOverrideSaveData','PrecinctHeat','PrecinctId','PrecinctData','LawPrecinct','PoliceDistrict','GameShapeSaveData','GameShapeId','GameShape','HeatRequestType','HeatRequestFlags','HeatRequestValue','HeatRequestOwner','RequestId','Key','SaveKey')

def hashes():
    result=collections.defaultdict(set)
    names=set()
    for word in WORDS:
        for form in (word,word.lower(),word[0].lower()+word[1:]):
            names.add(form)
            for pre in ('b','m_','m_b','i','f','s','n','a','v','arr','vec','m_au','m_a'):
                names.add(pre+form)
            for suffix in ('s','List','Array','Data','SaveData','Id','Name','Key','Type','State','Hash','Flags','Value'):
                names.add(form+suffix)
    for n in names:result[money.joaat(n)].add(n)
    return result

def analyze(paths,db=None):
    if not 1<=len(paths)<=20:raise ValueError('Select 1–20 decrypted saves')
    data=[la.read(p)[1] for p in paths]
    if not all(LAW in s for s in data):raise ValueError('ScriptLaw missing')
    guesses=hashes()
    all_targets=set(TARGETS)
    matrices=[]
    occurrences=collections.defaultdict(list)
    for i,sections in enumerate(data):
        fields={}
        for h,(_,raw,obj) in sections.items():
            for path,v in la.walk(obj):
                key=path[-1]
                match=la.HASH_KEY.fullmatch(key) if isinstance(key,str) else None
                if match:
                    k=int(match[1],16)
                    if h==LAW:all_targets.add(k)
                    if k in TARGETS:
                        occurrences[k].append({'fileIndex':i,'section':f'{h:08x}','path':list(path),'value':la.small(v)})
                if h==LAW and not isinstance(v,(dict,list)):
                    fields[path]=v
        matrices.append(fields)
    rows=[]
    for path in sorted(set().union(*(m.keys() for m in matrices)),key=str):
        present=[path in m for m in matrices];values=[m.get(path) for m in matrices]
        varying=len({json.dumps([p,v],sort_keys=True) for p,v in zip(present,values)})>1
        rows.append({'path':list(path),'label':la.readable(path),'values':values,'present':present,'varying':varying})
    matches=(db or hd.Database()).lookup_many([f'{k:08x}' for k in all_targets])
    candidates=[]
    for k in sorted(all_targets):
        name=la.label(k)
        records=matches[f'{k:08x}']
        exact=[]
        for r in records:
            for n in (r.get('name') or r.get('names') or '').split(' | '):
                if n and money.joaat(n)==k:exact.append(n)
        candidates.append({'hash':f'{k:08x}','knownName':name,'exactCaseDatabaseNames':sorted(set(exact)),
                           'dictionaryHypotheses':sorted(guesses[k]),'database':records,'occurrences':occurrences[k],
                           'note':'A matching hash is not proof of meaning or runtime effect.'})
    return {'files':[Path(p).name for p in paths],'scriptLawBytes':[len(s[LAW][1]) for s in data],
            'scriptLawSha256':[la.digest(s[LAW][1]) for s in data],
            'distinctScriptLawBlocks':len({s[LAW][1] for s in data}),
            'scalarFields':len(rows),'varyingFields':sum(r['varying'] for r in rows),
            'testedDictionaryNames':sum(map(len,guesses.values())),
            'fields':rows,'keys':candidates,
            'rawScriptLaw':[s[LAW][2] for s in data],
            'limitations':'No runtime test. Zero identifiers do not prove zero wanted level; arrays may change index. No speculative mutation.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('saves',nargs='+');p.add_argument('--output');a=p.parse_args()
    r=analyze(a.saves);s=json.dumps(r,ensure_ascii=True,indent=2)
    if a.output:Path(a.output).write_text(s,encoding='utf-8')
    else:print(s)

if __name__=='__main__':main()
