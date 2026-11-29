"""Read-only local GTA VI hash lookup, preserving upstream evidence and collisions."""
import argparse
import csv
import json
import re
from pathlib import Path
import local_analysis as la

ROOT=Path(__file__).resolve().parents[1]/'data'/'hash-database'
HEX=re.compile(r'^(?:0x|\$0x)?([0-9a-fA-F]{1,16})$')
FOCUS=re.compile(r'god.?mode|invincib|never.?wanted|no.?cops|ignore.?police|police.?ignore|can.?be.?damaged|damage.?proof|wanted.?level',re.I)

def normalize(value):
    m=HEX.fullmatch(str(value).strip())
    if not m:raise ValueError('Expected a hexadecimal hash')
    return m[1].lower().zfill(8 if len(m[1])<=8 else 16)

class Database:
    def __init__(self,root=ROOT):
        self.root=Path(root)
        self.data=self.root/'data'
        if not (self.data/'save'/'json_keys.tsv').is_file():
            raise FileNotFoundError('Local hash database missing: '+str(self.root))
    def tables(self):
        return sorted(self.data.glob('*/*.tsv'))
    def rows(self,file):
        with file.open(encoding='utf-8-sig',newline='') as f:
            for row in csv.DictReader(f,delimiter='\t'):
                yield row
    def category(self,file):
        return file.parent.name
    def record(self,file,row):
        category=self.category(file)
        return {'table':file.relative_to(self.data).as_posix(),'category':category,
                'evidenceClass':'save-specific' if category=='save' else 'native-not-save' if category=='natives' else 'candidate-only',
                **row}
    def lookup_many(self,values):
        targets={normalize(v) for v in values}
        found={h:[] for h in targets}
        shards={h[0] for h in targets if len(h)==8}
        for f in self.tables():
            if f.parent.name=='community' and f.stem.rsplit('_',1)[-1] not in shards:continue
            if f.parent.name=='natives' and not any(len(h)==16 for h in targets):continue
            for row in self.rows(f):
                try:h=normalize(row.get('hash',''))
                except ValueError:continue
                if h in targets:found[h].append(self.record(f,row))
        return found
    def lookup(self,value):
        h=normalize(value)
        return {'hash':h,'matches':self.lookup_many([h])[h]}
    def search(self,term,limit=100,category=None):
        if not term.strip() or not 1<=limit<=1000:raise ValueError('Nonempty search and limit 1..1000 required')
        q=term.casefold()
        results=[];total=0
        for f in self.tables():
            if category and f.parent.name!=category:continue
            for row in self.rows(f):
                if any(q in (row.get(k) or '').casefold() for k in ('name','names','namespace','game_label','meaning','other_names','title')):
                    total+=1
                    if len(results)<limit:results.append(self.record(f,row))
        return {'query':term,'total':total,'matches':results,'truncated':total>len(results)}
    def focus(self):
        results=[];counts={}
        for f in self.tables():
            n=0
            for row in self.rows(f):
                if any(FOCUS.search(row.get(k) or '') for k in ('name','names','game_label','meaning','other_names')):
                    n+=1
                    if len(results)<500:results.append(self.record(f,row))
            if n:counts[f.relative_to(self.data).as_posix()]=n
        return {'counts':counts,'total':sum(counts.values()),'matches':results,'truncated':sum(counts.values())>len(results)}
    def analyze(self,paths):
        keys=set();sections=set()
        for p in paths:
            _,ss=la.read(p)
            sections.update(ss)
            for _,_,obj in ss.values():
                for path,v in la.walk(obj):
                    k=path[-1]
                    m=la.HASH_KEY.fullmatch(k) if isinstance(k,str) else None
                    if m:keys.add(int(m[1],16))
        unknown={h for h in keys if not la.label(h)}
        targets={f'{h:08x}' for h in unknown|{h for h in sections if h not in la.savekeys.SECTION_NAMES}}
        matches=self.lookup_many(targets)
        report=[]
        for h,rows in sorted(matches.items()):
            v=int(h,16)
            named=[r for r in rows if r.get('name') or r.get('names') or r.get('other_names')]
            specific=[r for r in named if r['table'] in ('save/json_keys.tsv','save/sections.tsv') and r.get('name')]
            candidates=[r for r in named if r not in specific]
            report.append({'hash':h,'unknownKey':v in unknown,'unnamedSection':v in sections and v not in la.savekeys.SECTION_NAMES,
                           'status':'save-specific name' if specific else 'unverified candidate' if candidates else 'unresolved',
                           'matches':rows,'saveSpecific':specific,'candidates':candidates})
        return {'files':[Path(p).name for p in paths],'unknownKeys':len(unknown),'unnamedSections':sum(h not in la.savekeys.SECTION_NAMES for h in sections),
                'uniqueTargets':len(targets),'saveSpecificKeys':sum(r['unknownKey'] and bool(r['saveSpecific']) for r in report),
                'candidateKeys':sum(r['unknownKey'] and r['status']=='unverified candidate' for r in report),
                'unresolvedKeys':sum(r['unknownKey'] and r['status']=='unresolved' for r in report),
                'results':report,'warning':'Hash matches are not proof of game behavior; community matches are not verified save keys.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('lookup');a.add_argument('hash')
    a=s.add_parser('search');a.add_argument('term');a.add_argument('--category');a.add_argument('--limit',type=int,default=100)
    s.add_parser('focus')
    a=s.add_parser('analyze');a.add_argument('saves',nargs='+')
    p.add_argument('--output');args=p.parse_args();db=Database()
    r={'lookup':lambda:db.lookup(args.hash),'search':lambda:db.search(args.term,args.limit,args.category),'focus':db.focus,'analyze':lambda:db.analyze(args.saves)}[args.cmd]()
    out=json.dumps(r,ensure_ascii=True,indent=2)
    if args.output:Path(args.output).write_text(out,encoding='utf-8')
    else:print(out)
if __name__=='__main__':main()
