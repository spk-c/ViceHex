from pathlib import Path
import sys,json,time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
from hash_database import Database
db=Database()
base=Path('data/consoles/54E6FD593A6E/sessions/20261129-153708/dec')
paths=sorted(p for p in base.glob('*/*') if p.is_file() and (p.name.startswith('SARC') or p.name=='memory.dat'))
out=Path('data/research/20261129-153708')
t=time.perf_counter()
r=db.analyze(paths)
(out/'hash-database-matches.json').write_text(json.dumps(r,indent=2,ensure_ascii=True),encoding='utf-8')
print(json.dumps({k:v for k,v in r.items() if k!='results'},indent=2))
for item in r['results']:
    if item['status']!='unresolved' or item['hash'] in ('2b1468f0','9e9b78e2'):
        print(json.dumps({k:item[k] for k in ('hash','status','saveSpecific','candidates')},ensure_ascii=True)[:1100])
print('seconds',round(time.perf_counter()-t,2))
r=db.focus()
(out/'hash-database-focus.json').write_text(json.dumps(r,indent=2,ensure_ascii=True),encoding='utf-8')
print('FOCUS',r['total'],r['counts'])
for row in r['matches']:
    if row['category'] in ('save','natives') and any(w in str(row.get('name','') or row.get('names','')).lower() for w in ('invincib','wanted','godmode','police')):
        print(json.dumps(row,ensure_ascii=True)[:500])
