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
