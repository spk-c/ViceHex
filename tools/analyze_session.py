"""Generate local reports for a ViceHex download session."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
import local_analysis as la

def run(session, out):
    session=Path(session)
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    reports=[]
    saves=[]
    for d in sorted((session/'dec').iterdir()):
        if not d.is_dir(): continue
        name='memory.dat' if d.name=='sdimg_sce_sdmemory' else d.name.removeprefix('sdimg_SAVEDATA')
        f=d/name
        if not f.is_file(): continue
        r=la.inspect(f)
        (out/(name+'.inspect.json')).write_text(json.dumps(r,indent=2,ensure_ascii=True),encoding='utf-8')
        saves.append((name,f))
        reports.append({'file':name,'bytes':r['bytes'],'sections':len(r['sections']),
                        'knownKeys':r['knownKeys'],'unknownKeys':r['unknownKeys'],
                        'unknownSections':[s['hash'] for s in r['sections'] if not s['name']],
                        'world':r['world'],'player':r['player'],'levels':r['levels'],'growth':r['growth'],
                        'focus':{k:v for k,v in r['focusSections'].items() if k in ('138c815f','e528fe31')},
                        'candidateGuesses':[c for c in r['candidates'] if c['guess']]})
        mod=session/'mod'/d.name/name
        if mod.is_file():
            diff=la.compare(f,mod,500)
            (out/(name+'.original-vs-modified.json')).write_text(json.dumps(diff,indent=2,ensure_ascii=True),encoding='utf-8')
            reports[-1]['modifiedDiff']=[{k:v for k,v in s.items() if k!='samples'} for s in diff['changedSections']]
            reports[-1]['unchangedSections']=diff['unchangedSections']
    for i,(name,a) in enumerate(saves):
        for other,b in saves[i+1:]:
            r=la.compare(a,b,100)
            (out/(name+'-vs-'+other+'.json')).write_text(json.dumps(r,indent=2,ensure_ascii=True),encoding='utf-8')
    (out/'summary.json').write_text(json.dumps(reports,indent=2,ensure_ascii=True),encoding='utf-8')
    print(json.dumps([{'file':r['file'],'bytes':r['bytes'],'sections':r['sections'],'knownKeys':r['knownKeys'],'unknownKeys':r['unknownKeys'],'unknownSections':r['unknownSections'],'world':r['world'],'candidateGuesses':r['candidateGuesses'][:20], 'modifiedDiff':r.get('modifiedDiff'), 'unchangedSections':r.get('unchangedSections')} for r in reports],indent=2,ensure_ascii=True))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('session');p.add_argument('out');a=p.parse_args();run(a.session,a.out)
