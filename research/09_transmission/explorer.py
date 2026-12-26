"""Generate the offline explorer from aggregate network output only."""
from pathlib import Path
import json,sys
import pandas as pd
sys.path.insert(0,'src')
from network import PANELS
path=Path(sys.argv[1])
t=pd.read_csv(path/'network.csv')
e=pd.read_csv(path/'edges.csv')
obj={}
for p,g in t.groupby('panel',sort=False):
    names=PANELS[p].split()
    obj[p]={'names':names,'weeks':{}}
    for d,h in g.groupby('end'):
        obj[p]['weeks'][d]={}
        for r in h.itertuples():
            m=e[(e.panel==p)&(e.end==d)&(e.horizon==r.horizon)].pivot(index='receiver',columns='source',values='share').loc[names,names]
            obj[p]['weeks'][d][str(r.horizon)]={'v':[r.outward,r.inward,r.net,r.total],'m':m.values.tolist()}
template=Path('src/explorer.html').read_text()
Path(sys.argv[2]).write_text(template.replace('__JSON__',json.dumps(obj,separators=(',',':'))),encoding='utf8')
