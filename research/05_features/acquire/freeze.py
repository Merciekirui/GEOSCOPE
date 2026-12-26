"""Keep a compact, reproducible Brent vintage panel with source hashes."""
from pathlib import Path
import hashlib,pandas as pd
out=[];log=[]
c=pd.read_csv('input/catalogue.csv')
days=c.loc[c.series.eq('DCOILBRENTEU')&(c.vintage>='2024-12-01'),'vintage']
for day in days:
    p=Path('tmp/vintages')/(day+'.csv')
    url='https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=DCOILBRENTEU&vintage_date='+day
    if not p.is_file():
        log.append([day,'missing',url,None,None]);continue
    q=pd.read_csv(p)
    assert list(q)==['observation_date','DCOILBRENTEU_'+day.replace('-','')]
    q.columns=['date','value']
    q=q[q.date>='2024-09-01'].dropna().sort_values('date')
    assert q.date.is_unique and q.date.max()<=day
    log.append([day,'read',url,hashlib.sha256(p.read_bytes()).hexdigest(),q.date.max()])
    out.append(q.assign(vintage=day))
pd.concat(out).to_csv('input/editions.csv',index=False)
pd.DataFrame(log,columns=['vintage','state','url','sha256','last_observation']).to_csv('input/editions_index.csv',index=False)
