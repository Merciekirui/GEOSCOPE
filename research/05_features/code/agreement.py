"""Compare completed labels from two readers. Uses only the standard library."""
import json,sys
from collections import Counter
from pathlib import Path
def load(p,who):
    """Validate the reader identity and blind labels before matching records."""
    data=json.loads(Path(p).read_text(encoding='utf8'))
    if data.get('reader')!=who or data.get('set')!='blind':raise ValueError('Expected an independent blind export for reader '+who)
    rows=data['labels']
    if len(rows)!=60 or len({r['id'] for r in rows})!=60:raise ValueError('Expected 60 unique IDs')
    for r in rows:
        a,b=r['relevance'],r['direction']
        if a not in ('yes','no','uncertain') or b not in ('disruption','relief','mixed','unclear','unrelated') or ((a=='no')!=(b=='unrelated')) or (a=='uncertain' and b!='unclear'):
            raise ValueError('Missing or inconsistent answers for '+r['id'])
    return {r['id']:r for r in rows}
def stats(a,b,k):
    """Tabulate the two readers’ labels and calculate agreement for one field."""
    counts=Counter((a[i][k],b[i][k]) for i in a)
    n=len(a)
    if not n:return {'n':0,'agreement':None,'kappa':None}
    left=Counter(r[k] for r in a.values())
    right=Counter(r[k] for r in b.values())
    po=sum(v for (x,y),v in counts.items() if x==y)/n
    pe=sum(left[v]*right[v] for v in left)/n**2
    return dict(n=n,agreement=po,kappa=(po-pe)/(1-pe) if pe<1 else None,reader_A=left,reader_B=right,table={x+' / '+y:v for (x,y),v in counts.items()})
def compare(a,b):
    """Match reader IDs and restrict direction comparisons to jointly relevant items."""
    if a.keys()!=b.keys():raise ValueError('Mismatched IDs')
    shared={i for i in a if a[i]['relevance']==b[i]['relevance']=='yes'}
    return {'relevance':stats(a,b,'relevance'),'direction_all':stats(a,b,'direction'),
            'direction_both_relevant':stats({i:a[i] for i in shared},{i:b[i] for i in shared},'direction'),
            'review':[i for i in a if any(a[i][k]!=b[i][k] for k in ('relevance','direction'))]}
if __name__=='__main__':print(json.dumps(compare(load(sys.argv[1],'A'),load(sys.argv[2],'B')),indent=2))
