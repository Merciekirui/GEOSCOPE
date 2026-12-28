"""Retain counts per source file only, without reproducing the source text."""
from pathlib import Path as _Path
import sys as _sys
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "shared"))
import json,sys,hashlib,zipfile,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from cues import markers
GOLD={'civil-unrest','embargo','prohibiting','geopolitical-tension','trade-financial-tension','crisis'}
def audit(path,out):
    """Check the completeness and consistency of the news archive."""
    z=zipfile.ZipFile(path)
    assert z.comment.decode()=='9fa4cfc51b00e985e53f909919a9d4907a11ca8b'
    assert not z.testzip()
    rows=[];seen=set()
    for name in sorted(z.namelist()):
        if not name.endswith('.json') or '/Gold-standard/' not in name:continue
        samples=json.loads(z.read(name))
        d=dict(tp=0,fp=0,tn=0,fn=0)
        for a in samples:
            assert a['sentence_id'] not in seen
            seen.add(a['sentence_id'])
            truth=bool({e['event_type'].lower() for e in a['golden-event-mentions']}&GOLD)
            pred=bool(markers(a['sentence'])['geopolitical'])
            d[('t' if pred==truth else 'f')+('p' if pred else 'n')]+=1
        rows.append([hashlib.sha256(name.encode()).hexdigest(),len(samples),*d.values()])
    with open(out,'w') as f:
        w=csv.writer(f); w.writerow(['document_hash','sentences','tp','fp','tn','fn']);w.writerows(rows)
    print('files',len(rows),'sentences',len(seen),'tp,fp,tn,fn',[sum(r[i] for r in rows) for i in range(2,6)])
if __name__=='__main__':audit(sys.argv[1],sys.argv[2])
