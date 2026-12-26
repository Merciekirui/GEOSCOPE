"""Retain the most recent usable adjacent pair in each dollar release."""
import pandas as pd
from pathlib import Path
import hashlib
d=pd.read_csv('input/catalogue.csv')
days=d.loc[d.series.eq('DTWEXBGS') & (d.vintage>='2021-11-01'),'vintage']
rows=[]
for v in days:
    p=Path('tmp/vintages')/(v+'.csv')
    s=pd.read_csv(p,index_col=0,parse_dates=[0]).iloc[:,0]
    assert s.name=='DTWEXBGS_'+v.replace('-','') and s.index.is_unique
    s=s.asfreq('B')
    r=s.pct_change(fill_method=None).dropna()
    t=r.index[-1]
    assert t<=pd.Timestamp(v) and s.loc[t]>0
    rows.append([v,t-pd.offsets.BDay(),t,s.loc[t],abs(r.iloc[-1])*100,hashlib.sha256(p.read_bytes()).hexdigest()])
pd.DataFrame(rows,columns='vintage previous observed level abs_move_pct sha256'.split()).to_csv('input/dollar.csv',index=False)
