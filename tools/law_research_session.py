import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
import law_research as lr
root=Path('data/consoles/54E6FD593A6E/sessions/20261129-153708')
paths=sorted(p for p in (root/'dec').glob('*/*') if p.is_file() and (p.name.startswith('SARC') or p.name=='memory.dat'))
paths.extend(p for p in (root/'mod').glob('*/*') if p.is_file() and p.name=='memory.dat')
r=lr.analyze(paths)
out=Path('data/research/20261129-153708/script-law-report.json')
out.write_text(json.dumps(r,ensure_ascii=True,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in r.items() if k not in ('keys','rawScriptLaw')},ensure_ascii=True,indent=2))
print('RAW',json.dumps(r['rawScriptLaw'][0],ensure_ascii=True))
for row in r['keys']:
    if row['knownName'] is None or row['hash'] in ('cdcc399f','d24a83ea','82d61771','cb4d2fd6'):
        print(json.dumps({k:v for k,v in row.items() if k not in ('occurrences','database')},ensure_ascii=True))
        print('CONTEXT',json.dumps(row['occurrences'][:12],ensure_ascii=True))
        print('DB',json.dumps(row['database'],ensure_ascii=True)[:1500])
