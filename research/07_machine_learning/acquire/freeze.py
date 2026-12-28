"""Verify every archived value before compressing an edition to a final-series endpoint."""
from pathlib import Path
import hashlib,pandas as pd,numpy as np
def freeze():
    """Verify release history and store the endpoint and changes for each price edition."""
    v=pd.read_csv('input/catalogue.csv')
    catalogue=v[(v.series=='DCOILBRENTEU')&(v.vintage>='2015-01-01')]
    b=pd.read_csv('input/brent.csv',index_col=0).value
    rows=[];deltas=[]
    for t in catalogue.vintage:
        p=Path('tmp/vintages')/(t+'.csv')
        raw=pd.read_csv(p,index_col=0)
        assert list(raw)==['DCOILBRENTEU_'+t.replace('-','')]
        r=raw.iloc[:,0].loc['2015-01-02':].dropna()
        date=r.index.max()
        assert r.index.is_unique and r.index.is_monotonic_increasing and date<=t
        expected=b.loc[:date]
        assert r.index.isin(expected.index).all()
        r=r.reindex(expected.index)
        diff=r.ne(expected)&~(r.isna()&expected.isna())
        for dt in r[diff].index:deltas.append([t,dt,r.at[dt]])
        assert r.notna().any()
        rows.append([t,date,r.count(),diff.sum(),hashlib.sha256(p.read_bytes()).hexdigest(),'https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=DCOILBRENTEU&vintage_date='+t])
    out=pd.DataFrame(rows,columns=['vintage','last_quote','quotes','changes','sha256','url'])
    out.to_csv('input/editions.csv',index=False)
    pd.DataFrame(deltas,columns=['vintage','date','replacement']).to_csv('input/changes.csv',index=False)
    print('Archived editions',len(out),'differences vs snapshot',len(deltas))
if __name__=='__main__':freeze()
