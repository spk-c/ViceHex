"""ViceHex offline JSAV research tools. Never connect to a network."""
import argparse
import collections
import hashlib
import json
import re
import struct
from pathlib import Path

import money
import savekeys

MAX_SIZE = 64 * 1024 * 1024
HASH_KEY = re.compile(r'^\$0x([0-9a-fA-F]{8})$')
FOCUS = re.compile(r'god.?mode|invincib|never.?wanted|ignore.?police|can.?be.?damaged|damage.?proof|wanted|police|heat|health|armour|armor|criminal|relationship', re.I)
GUESSES = ('GodMode', 'godmode', 'bGodMode', 'Invincible', 'invincible', 'bInvincible', 'IsInvincible', 'NeverWanted', 'neverwanted', 'bNeverWanted', 'IgnorePolice', 'bIgnorePolice', 'CanBeDamaged', 'bCanBeDamaged', 'DamageProof', 'bDamageProof', 'WantedLevel', 'wantedLevel', 'CurrentWantedLevel', 'MaxWantedLevel', 'bPoliceIgnorePlayer', 'PoliceIgnorePlayer', 'HeatLevel', 'heatLevel', 'fHealth', 'fMaxHealth')
FOCUS_IDS = {0x138c815f, 0xe528fe31, 0x22a87829, 0x765fb4e3, 0x930cf081}
# Descriptive roles from existing parsers, not recovered original engine names.
SECTION_ROLES = {
    0xd3f59a5e: 'Inventory (money.py)',
    0x0635cbd9: 'Statistics (savedit.py)',
    0xdbf71c51: 'Compendium (compendium.py)',
    0xe4fcc5fa: 'Collectible tables (collectibles2.py)',
    0x6df5d2cf: 'Cheat unlock list A (cheatdata.py)',
    0x7f587594: 'Cheat unlock list B (cheatdata.py)',
    0x038b7dfc: 'Empty unlock list (cheatdata.py)',
    0x84ca8078: 'Empty unlock list (cheatdata.py)',
}

def digest(data):
    return hashlib.sha256(data).hexdigest()

def load(data):
    if len(data) < 16 or len(data) > MAX_SIZE or data[:4] != b'JSAV':
        raise ValueError('Not a supported decrypted JSAV file')
    count = sum(struct.unpack_from('<II', data, 8))
    if not 0 < count <= 4096 or 16 + 20 * count > len(data):
        raise ValueError('Invalid section table')
    result = {}
    last = 16 + 20 * count
    for i in range(count):
        h, a, b, offset, size = struct.unpack_from('<IIIII', data, 16 + 20*i)
        if h in result or offset < last or size == 0 or offset + size > len(data):
            raise ValueError('Invalid or overlapping section: %08x' % h)
        raw = data[offset:offset+size]
        obj = json.loads(raw)
        result[h] = (offset, raw, obj)
        last = offset + size
    return result

def read(path):
    with Path(path).open('rb') as f:
        data = f.read(MAX_SIZE + 1)
    return data, load(data)

def label(h):
    return savekeys.KEY_NAMES.get(h) or savekeys.SECTION_NAMES.get(h)

def walk(obj, path=()):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield path + (k,), v
            yield from walk(v, path + (k,))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield path + (i,), v
            yield from walk(v, path + (i,))

def readable(path):
    out = []
    for k in path:
        m = HASH_KEY.fullmatch(k) if isinstance(k,str) else None
        out.append(label(int(m[1],16)) or k if m else k)
    return out

def small(v):
    if isinstance(v, (dict,list)):
        return {'type': type(v).__name__, 'length': len(v)}
    if isinstance(v,str) and len(v)>180:
        return v[:180]+'...'
    return v

def inspect(path):
    data, sections = read(path)
    unknown = collections.Counter()
    known = collections.Counter()
    locations = collections.defaultdict(set)
    candidates = []
    guess = collections.defaultdict(list)
    for name in GUESSES:
        guess[money.joaat(name)].append(name)
    for h, (_, raw, obj) in sections.items():
        for p, v in walk(obj):
            k = p[-1]
            m = HASH_KEY.fullmatch(k) if isinstance(k,str) else None
            if not m:
                continue
            key = int(m[1],16)
            n = label(key)
            (known if n else unknown)[key] += 1
            if not n:
                locations[key].add('%08x' % h)
            if (n and FOCUS.search(n)) or key in guess:
                if len(candidates)<2000:
                    candidates.append({'section':'%08x'%h,'path':list(p),'name':n,'guess':guess.get(key,[]),'value':small(v)})
    result = {'file':Path(path).name,'bytes':len(data),'sha256':digest(data),
              'sections':[{'hash':'%08x'%h,'name':savekeys.SECTION_NAMES.get(h),'role':SECTION_ROLES.get(h),'offset':off,'bytes':len(raw),'sha256':digest(raw)} for h,(off,raw,_) in sections.items()],
              'knownKeys':len(known),'unknownKeys':len(unknown),
              'unknown':[{'hash':'%08x'%k,'count':n,'sections':sorted(locations[k]),'role':SECTION_ROLES.get(k)} for k,n in unknown.most_common()],
              'candidates':candidates,
              'focusSections': {('%08x'%h):[{'path':list(p),'label':readable(p),'value':small(v)} for p,v in walk(sections[h][2]) if not isinstance(v,(dict,list))][:250] for h in sorted(FOCUS_IDS & sections.keys())}}
    for mod in ('world','player','levels','growth'):
        try:
            result[mod] = __import__(mod).read(data)
        except Exception as e:
            result[mod] = {'error':str(e)}
    return result

def changes(a,b,path=()):
    if type(a) is not type(b):
        yield path,'type',small(a),small(b)
    elif isinstance(a,dict):
        for k in sorted(a.keys() | b.keys()):
            if k not in a:
                yield path+(k,),'added',None,small(b[k])
            elif k not in b:
                yield path+(k,),'removed',small(a[k]),None
            else:
                yield from changes(a[k],b[k],path+(k,))
    elif isinstance(a,list):
        for i,(x,y) in enumerate(zip(a,b)):
            yield from changes(x,y,path+(i,))
        if len(a)!=len(b):
            yield path,'array-length',len(a),len(b)
    elif a!=b:
        yield path,'value',small(a),small(b)

def compare(old,new,limit=200):
    a,sa=read(old); b,sb=read(new)
    return _compare_sections(a,b,sa,sb,limit,None,None)


def compare_bytes(a,b,limit=200,total_limit=None,section=None):
    return _compare_sections(a,b,load(a),load(b),limit,total_limit,section)


def _compare_sections(a,b,sa,sb,limit,total_limit,section):
    if not 0<=limit<=10000 or (total_limit is not None and not 0<=total_limit<=10000):
        raise ValueError('limit must be 0..10000')
    rows=[]
    remaining=total_limit
    for h in sorted(sa.keys() | sb.keys()):
        if section is not None and h != section:
            continue
        x,y=sa.get(h),sb.get(h)
        if x and y and x[1]==y[1]:
            continue
        row={'hash':'%08x'%h,'name':savekeys.SECTION_NAMES.get(h),'role':SECTION_ROLES.get(h),'oldBytes':len(x[1]) if x else None,'newBytes':len(y[1]) if y else None}
        if x and y:
            count=0; samples=[]
            for p,k,oldv,newv in changes(x[2],y[2]):
                count+=1
                if len(samples)<limit and (remaining is None or remaining>0):
                    samples.append({'path':list(p),'label':readable(p),'kind':k,'old':oldv,'new':newv})
                    if remaining is not None:
                        remaining-=1
            row.update(changes=count,samples=samples,truncated=count>len(samples),formatOnly=count==0)
        else:
            row.update(changes=None,status='added' if y else 'removed')
        rows.append(row)
    return {'oldBytes':len(a),'newBytes':len(b),'oldSha256':digest(a),'newSha256':digest(b),'changedSections':rows,
            'unchangedSections':sum(sa[h][1]==sb[h][1] for h in sa.keys() & sb.keys() if section is None or h==section),
            'sectionFilter':None if section is None else '%08x'%section}

def hexview(path,offset=0,length=256):
    data,_=read(path)
    if not 0<=offset<=len(data) or not 0<=length<=65536:
        raise ValueError('Invalid hex range')
    lines=[]
    for i in range(offset,min(offset+length,len(data)),16):
        block=data[i:min(i+16,offset+length)]
        lines.append('%08x  %-47s  %s'%(i,block.hex(' '),''.join(chr(x) if 32<=x<127 else '.' for x in block)))
    return '\n'.join(lines)

def edit_copy(source, destination, edits):
    import savedit
    data,_=read(source)
    if not isinstance(edits,dict) or not set(edits)<= {'money','ammo','stats','guns','completion','world','raw'}:
        raise ValueError('Unsupported edits')
    new,log=savedit.apply(data,edits)
    load(new)
    if not log or new==data:
        raise ValueError('No change')
    # Exclusive creation: never overwrite input or any existing file.
    with Path(destination).open('xb') as f:
        f.write(new)
    return {'output':str(destination),'sha256':digest(new),'edits':log}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    s=sub.add_parser('inspect');s.add_argument('save')
    s=sub.add_parser('diff');s.add_argument('old');s.add_argument('new');s.add_argument('--limit',type=int,default=200)
    s=sub.add_parser('hex');s.add_argument('save');s.add_argument('--offset',type=lambda x:int(x,0),default=0);s.add_argument('--length',type=int,default=256)
    s=sub.add_parser('edit-copy');s.add_argument('source');s.add_argument('destination');s.add_argument('edits')
    a=p.parse_args()
    if a.command=='hex':
        print(hexview(a.save,a.offset,a.length));return
    if a.command=='inspect': result=inspect(a.save)
    elif a.command=='diff': result=compare(a.old,a.new,a.limit)
    else: result=edit_copy(a.source,a.destination,json.loads(Path(a.edits).read_text(encoding='utf-8-sig')))
    print(json.dumps(result,ensure_ascii=True,indent=2))

if __name__=='__main__':
    main()
