"""Run research against the downloaded local saves, leaving originals intact."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
import research_tools as rt
import local_analysis as la

def run(session,out):
    paths=sorted(p for p in (session/'dec').glob('*/*') if p.is_file() and (p.name.startswith('SARC') or p.name=='memory.dat'))
    r=rt.corpus(paths)
    out.mkdir(parents=True,exist_ok=True)
    (out/'research-matrix.json').write_text(json.dumps(r,indent=2,ensure_ascii=True),encoding='utf-8')
    pos={p.name:rt.positions(p) for p in paths}
    (out/'positions.json').write_text(json.dumps(pos,indent=2,ensure_ascii=True),encoding='utf-8')
    print(json.dumps({k:v for k,v in r.items() if k!='matrix'},indent=2))
    print('Matrix rows',len(r['matrix']),'varying',sum(x['varying'] for x in r['matrix']))
    print('Position records', {k:len(v) for k,v in pos.items()})
    a=next(p for p in paths if p.name=='memory.dat')
    for name,e in rt.PRESETS.items():
        dest=out/(name.replace(' ','-').replace(':','').replace('+','plus')+'.jsav')
        if not dest.exists():
            try:
                result=la.edit_copy(a,dest,e)
                print('PRESET',name,'OK',len(result['edits']))
            except Exception as exc:print('PRESET',name,'FAILED',repr(exc))
    # Use another real saved position as a test coordinate, not invented location.
    other=next(p for p in paths if p.name=='SARC0000')
    xyz=next(x['xyz'] for x in pos[other.name] if x['path']==list(rt.POS))
    dest=out/'position-test.jsav'
    if not dest.exists():
        result=la.edit_copy(a,dest,rt.position_edits(a,*xyz))
        d=la.compare(a,dest)
        print('POSITION',len(d['changedSections']),d['unchangedSections'],d['changedSections'][0]['changes'])
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
