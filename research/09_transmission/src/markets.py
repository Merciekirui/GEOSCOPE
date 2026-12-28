from pathlib import Path
import hashlib
import numpy as np
import pandas as pd
SP='bf73913b5dd34f084b86c4430410dca0f066621c5d7ac3f2ddbd3d309bb9f16c'
def load(sp):
    """Read and validate the observations required for the comparison."""
    m=pd.read_csv('input/markets.csv',parse_dates=['date'])
    quotes={k:g.set_index('date').value for k,g in m.groupby('name')}
    quotes['NASI_short']=quotes.pop('NASI')
    quotes['NASI']=quotes.pop('NASI_history')
    older=pd.read_csv('input/gold.csv',parse_dates=['date']).set_index('date')
    assert older.status.eq('ok').equals(older.value.notna())
    quotes['Gold']=pd.concat([older.value,quotes['Gold']])
    if sp:
        assert hashlib.sha256(Path(sp).read_bytes()).hexdigest()==SP,'Wrong index edition'
        quotes['SP500']=pd.read_csv(sp,parse_dates=[0],index_col=0).SP500
    data={}
    for k,s in quotes.items():
        assert s.index.is_unique and s.index.is_monotonic_increasing
        if k not in ['NASI','NASI_short','US10Y']:
            assert s.index.equals(pd.bdate_range(*s.index[[0,-1]])),k
        r=100*(s.diff() if k=='US10Y' else s.pct_change(fill_method=None))
        data[k]=pd.DataFrame({'start':s.index.to_series().shift(),'move':r,'abs':r.abs()})
    return data
def describe(data,out):
    """Summarise event periods and build Friday averages with observation counts."""
    events=[];corr=[];wc={};wm={}
    for k,x in data.items():
        y=x['abs'].resample('W-FRI')
        wc[k]=y.count().loc[:x.index.max()]
        wm[k]=y.mean().loc[:x.index.max()]
        for tag,a,b in [('before','2026-01-01','2026-02-27'),('March','2026-02-28','2026-03-31'),('later','2026-04-01','2026-12-24')]:
            g=x.loc[a:b].dropna()
            p=g.join(data['Brent'],rsuffix='_oil').dropna()
            p=p[p.start==p.start_oil]
            events.append([k,tag,len(g),g.index.min(),g.index.max(),g['abs'].mean(),g['abs'].median(),len(p),p.move.corr(p.move_oil),p['abs'].corr(p.abs_oil)])
        if k!='Brent':
            for w in [26,52,104]:
                r=wm[k].rolling(w).corr(data['Brent']['abs'].resample('W-FRI').mean())
                corr.extend([k,w,t,v] for t,v in r.loc['2026-01-02':'2026-12-18'].dropna().items() if t<=x.index.max())
    pd.DataFrame(events,columns='market period n first last mean_abs median_abs same_interval_n signed_corr abs_corr'.split()).to_csv(out/'events.csv',index=False)
    pd.DataFrame(corr,columns='market weeks end corr'.split()).to_csv(out/'rolling.csv',index=False)
    counts=pd.DataFrame(wc).loc['2023-12-22':'2026-12-18']
    counts.to_csv(out/'counts.csv',index_label='friday')
    return pd.DataFrame(wm).reindex(counts.index),counts
