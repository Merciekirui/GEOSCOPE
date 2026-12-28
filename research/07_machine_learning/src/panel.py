"""Build the point-in-time dataset. Outcomes from later editions never generate a signal."""
from pathlib import Path
import numpy as np
import pandas as pd
from functools import lru_cache

FEATURES=['abs1','mean5','mean22','mean66','median22','sd22','ewma','down22','peak22',
          'return1','return5','return22','draw22','age','horizon']
SEQ=[f'r{i:02}' for i in range(22,0,-1)]

def signals(r,prices):
    """Build lagged predictors from observations available at each forecast origin."""
    # Percent returns are only built between adjacent grid points. Windows count valid returns.
    a=abs(r)
    v=np.mean(r[:22]**2)
    for z in r[22:]:v=.94*v+.06*z*z
    ret=lambda k:100*(np.prod(1+r[-k:]/100)-1)
    w=r[-22:]
    return [a[-1],a[-5:].mean(),a[-22:].mean(),a[-66:].mean(),np.median(a[-22:]),
        np.std(w,ddof=1),np.sqrt(v),np.sqrt(np.mean(np.minimum(w,0)**2)),a[-22:].max(),
        r[-1],ret(5),ret(22),100*(prices[-1]/prices[-22:].max()-1)]

class Archive:
    """Reconstruct the historical price series as it appeared in each dated release."""
    def __init__(self,path='input'):
        """Load recorded prices, edition dates and changes for later point-in-time queries."""
        path=Path(path)
        self.p=pd.read_csv(path/'brent.csv',index_col=0,parse_dates=[0]).value
        self.e=pd.read_csv(path/'editions.csv',index_col=0,parse_dates=[0,1])
        ch=pd.read_csv(path/'changes.csv',parse_dates=['vintage','date'])
        self.ch={k:g.set_index('date').replacement for k,g in ch.groupby('vintage')}
        assert self.e.index.is_unique and self.e.index.is_monotonic_increasing
        assert self.p.index.equals(pd.bdate_range(*self.p.index[[0,-1]]))
        assert (self.e.last_quote<=self.e.index).all()
    def prior(self,d):
        """Locate the most recent eligible edition before the requested date."""
        j=self.e.index.searchsorted(d)-1
        if j<0:raise ValueError('No earlier edition')
        return self.e.index[j]
    @lru_cache(None)
    def snapshot(self,v):
        """Reconstruct the price history for the selected release."""
        row=self.e.loc[v]
        px=self.p.loc[:row.last_quote].copy()
        if v in self.ch:
            delta=self.ch[v]
            assert delta.index.isin(px.index).all()
            px.loc[delta.index]=delta.to_numpy()
        assert px.count()==row.quotes and px.dropna().gt(0).all()
        return px,100*px.pct_change(fill_method=None)
    def build(self):
        """Construct the requested outputs from the prepared observations."""
        rows=[]
        for i,v in enumerate(self.e.index):
            px,r=self.snapshot(v)
            ok=r.dropna()
            if len(ok)<66:continue
            last=ok.index[-1]
            hist=ok.to_numpy()
            features=signals(hist,px.dropna().to_numpy())
            until=self.e.index[i+1] if i+1<len(self.e) else self.p.index[-1]
            for d in pd.bdate_range(v+pd.Timedelta(days=1),min(until,self.p.index[-1])):
                end=d+pd.offsets.BDay()
                age=(d-last).days
                k=np.busday_count(last.date(),end.date())
                rows.append([d,end,v,last,*features,age,k,*hist[-22:]])
        z=pd.DataFrame(rows,columns=['date','end','vintage','last']+FEATURES+SEQ).set_index('date')
        assert z.index.is_unique and (z.vintage<z.index).all() and (z['last']<=z.vintage).all()
        assert z.notna().all().all() and z.horizon.min()>=2
        return z
    def training(self,z,ref):
        """Select outcomes available for training at the current refit date."""
        v=self.prior(ref)
        _,r=self.snapshot(v)
        # Recreate the label as it stood on the fit date, including any provisional observations.
        t=z[z.end<ref].copy()
        t['y']=t.end.map(r.abs())
        t=t.dropna(subset=['y'])
        t=t[~((t.index.year!=t.end.dt.year)&(t.index.year>=2023))]
        assert len(t)>=252 and t.end.max()<=v<ref
        return t,v

def reference(path='input'):
    """Load the reference forecasts used to align the comparisons."""
    f=pd.read_csv(Path(path)/'forecasts.csv',parse_dates=['date','end','fit_date','vintage','last','fit_vintage','fit_end'])
    a=f[f.clock.eq('archive')].set_index('date').sort_index()
    a['full22']=f[f.clock.eq('prior')].set_index('date').consecutive
    assert a.index.is_unique and a.groupby(a.end.dt.year).size().to_dict()=={2024:248,2025:247,2026:243}
    return a

def match(db,z,a):
    """Check that the rebuilt panel agrees with the reference forecast dates and targets."""
    u=z.loc[a.index]
    for k in ['end','last','vintage','age','horizon']:assert u[k].equals(a[k]),k
    for k,m in [('median22','Median22'),('mean22','Mean22'),('abs1','Naive')]:
        assert np.allclose(u[k],a[m],atol=1e-8),k
    actual=(db.p.reindex(u.end).values/db.p.reindex(u.index).values-1)*100
    assert np.allclose(abs(actual),a.target,atol=1e-8)
