"""Read-only comparison of vehicle blocks in two decrypted JSAV files.

Match unique IDs and models, never guess correspondence from row order.
Save privately: the report contains only per-block sizes and changed ranges,
plus named state values. It cannot apply any edits.
"""
import argparse
import json
from pathlib import Path
import sys
from collections import Counter

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
import vehicle_editor as v
import vehicle_blocks as vb
import local_analysis as la


def records(data):
    _, rows=v._records(la.load(data)[v.SEC][1])
    counts=Counter(r.get(v.ID) for r in rows if isinstance(r,dict) and v._uint(r.get(v.ID)))
    out={}
    for row in rows:
        raw=v._payload(row)
        if raw is None or counts[row[v.ID]] != 1 or v.zlib.crc32(raw)!=row[v.CRC]:
            continue
        try:blocks=vb.parse(raw)
        except ValueError:continue
        out[row[v.ID]]=(raw[20:24],blocks)
    return out


def ranges(a,b):
    if len(a)!=len(b):
        return None
    out=[]
    for i,(x,y) in enumerate(zip(a,b)):
        if x!=y:
            if out and out[-1][1]==i:out[-1][1]+=1
            else:out.append([i,i+1])
    return out


def compare(a,b):
    old,new=records(a),records(b)
    result=[]
    model_changes=[]
    for key in sorted(old.keys() & new.keys()):
        model,x=old[key]; other,y=new[key]
        if model!=other:
            model_changes.append({'id':f'{key:08x}','beforeModelHash':model[::-1].hex(),'afterModelHash':other[::-1].hex()})
            continue
        blocks=[]
        for tag in sorted(x.keys()|y.keys()):
            p=x.get(tag,(0,b''))[1];q=y.get(tag,(0,b''))[1]
            if p==q and (tag in x)==(tag in y):continue
            blocks.append({'tag':tag,'beforeBytes':len(p),'afterBytes':len(q),
                           'changedRanges':ranges(p,q)})
        before={h:n for h,n,_ in vb.part_states(x)}
        after={h:n for h,n,_ in vb.part_states(y)}
        states=[{'hash':f'{h:08x}','name':vb.NAMES.get(h),'before':before.get(h),
                 'after':after.get(h)} for h in sorted(before.keys()|after.keys())
                if before.get(h)!=after.get(h)]
        old_parts, new_parts = Counter(vb.component_hashes(x)), Counter(vb.component_hashes(y))
        component_changes = {'added': [{'hash':f'{h:08x}','count':n} for h,n in sorted((new_parts-old_parts).items())],
                             'removed': [{'hash':f'{h:08x}','count':n} for h,n in sorted((old_parts-new_parts).items())]}
        old_appearance, new_appearance = vb.appearance_candidate(x), vb.appearance_candidate(y)
        if blocks:
            result.append({'id':f'{key:08x}','modelHash':model[::-1].hex(),
                           'blocks':blocks,'states':states,'components':component_changes,
                           'rgbCandidateBefore':old_appearance[1] if old_appearance else None,
                           'rgbCandidateAfter':new_appearance[1] if new_appearance else None})
    return {'matched':sum(old[k][0]==new[k][0] for k in old.keys()&new.keys()),
            'beforeOnly':len(old.keys()-new.keys()),'afterOnly':len(new.keys()-old.keys()),
            'changed':result,'modelChanges':model_changes,'warning':'Structural differences, not verified gameplay semantics.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before',type=Path)
    parser.add_argument('after',type=Path)
    args=parser.parse_args()
    a,_=la.read(args.before);b,_=la.read(args.after)
    print(json.dumps(compare(a,b),indent=2))


if __name__=='__main__':main()
