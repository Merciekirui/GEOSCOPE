"""Dated retrospective features. No future label enters a predictor calculation."""
import numpy as np
import pandas as pd
from pathlib import Path
from itertools import combinations
ROOT=Path(__file__).resolve().parents[1]
I=ROOT/'input'
def get(name,idx='date'):
    """Read the named observations from the relevant input or results files."""
    t=pd.read_csv(I/(name+'.csv'),low_memory=False)
    if idx is None:return t
    t[idx]=pd.to_datetime(t[idx])
    return t.set_index(idx).sort_index()
def stage(x):
    """Assign dates to the study periods used to separate development and evaluation."""
    return np.select([x.year<=2023,x.year==2024,x.year==2025,x.year==2026],
                  ['development','validation_24','validation_25','case_26'],default='outside')
def prior(t,x,key):
    """Only releases dated strictly earlier. Retain date to audit age and duplicated issues."""
    x=x.sort_values(key,kind='stable')
    assert x[key].is_unique and x[key].notna().all()
    f=pd.merge_asof(pd.DataFrame({'anchor':t}),x,on=None,left_on='anchor',right_on=key,allow_exact_matches=False).set_index('anchor')
    assert ((f[key]<f.index)|f[key].isna()).all()
    return f.rename_axis('date')
def history(level,yield_curve=False):
    """Construct the historical observations available to the forecast."""
    # Nonpositive WTI stays available for dollar differences. It cannot define a log price.
    p=level if yield_curve else level.where(level>0)
    v=p.diff()*100 if yield_curve else 100*(p/p.shift()-1)
    log=v if yield_curve else np.log(p).diff()*100
    a=v.abs()
    z=pd.DataFrame(dict(move=v,abs1=a,abs5=a.rolling(5).mean(),abs22=a.rolling(22).mean(),
                        log_or_bp=log,sd5=log.rolling(5).std(),sd22=log.rolling(22).std(),
                        rv5=log.pow(2).rolling(5).sum(),rv22=log.pow(2).rolling(22).sum(),
                        down22=log.clip(upper=0).pow(2).rolling(22).sum(),
                        up22=log.clip(lower=0).pow(2).rolling(22).sum()))
    if not yield_curve:z['draw22']=100*(p/p.rolling(22).max()-1)
    else:z['draw22']=np.nan
    base=log.shift().rolling(22)
    z['surprise_z']=((log-base.mean())/base.std().replace(0,np.nan))
    z['extreme3']=z.surprise_z.abs().ge(3).astype(float).where(z.surprise_z.notna())
    return z,v
def own(level,yield_curve=False):
    """Create lagged features from the market’s own price or yield history."""
    z,v=history(level,yield_curve)
    f=z.shift()
    f.insert(0,'observed_through',level.index.to_series().shift())
    y=pd.DataFrame({'end':level.index.to_series().shift(-1),'target':v.shift(-1).abs()})
    y['fold']=stage(level.index)
    y['purged']=y.end.notna()&(level.index.year!=y.end.dt.year)&(y.end.dt.year>=2024)
    y['fold']=y.fold.mask(y.purged,'purged')
    y['target_ok']=y.target.notna()&~y.purged
    return f,y
def markets(raw):
    """Assemble the series on their respective observation calendars."""
    frames={};features=[];targets=[]
    for m,x in raw.groupby('name'):
        v=x.value.sort_index()
        assert v.index.is_unique
        frames[m]=v
        f,y=own(v,m=='US10Y')
        features.append(f.assign(market=m))
        targets.append(y.assign(market=m))
    return frames,pd.concat(features),pd.concat(targets)
def pairs(frames):
    """Match markets by date before calculating their joint statistics."""
    # Recalculate both returns on the same weekday grid. A blank removes the adjoining moves.
    b=frames['Brent']
    w=frames['WTI'].reindex(b.index)
    spread=(b-w)
    X=pd.DataFrame({'spread':spread,'spread_diff':spread.diff(),'spread_mean5':spread.rolling(5).mean()})
    bmove=100*(b/b.shift()-1)
    for m,v in frames.items():
        if m=='Brent':continue
        q=v.reindex(b.index)
        r=100*q.diff() if m=='US10Y' else 100*(q.where(q>0)/q.where(q>0).shift()-1)
        X[m+'_move']=r
        X[m+'_abs']=r.abs()
        pair=bmove.rolling(22)
        X[m+'_cov22']=pair.cov(r)
        X[m+'_corr22']=pair.corr(r).where(r.rolling(22).std()>1e-9).clip(-1,1)
        X[m+'_beta22']=X[m+'_cov22']/pair.var().replace(0,np.nan)
    X['fx_basket']=X[['INR_move','EUR_move','JPY_move','ZAR_move']].mean(axis=1,skipna=False)
    # A fixed, non-oil stress measure avoids changing panel composition.
    parts=X[['ZAR_abs','JPY_abs','US10Y_abs']]
    X['stress3']=(parts/parts.shift().rolling(22).mean().replace(0,np.nan)).mean(axis=1,skipna=False)
    X=X.shift()
    X['observed_through']=X.index.to_series().shift()
    return X
def context(dates):
    """Align external controls with the requested forecast dates."""
    r=get('risk')
    r['risk_z30']=(r.GPRD-r.GPRD.shift().rolling(30).mean())/r.GPRD.shift().rolling(30).std()
    h=get('hormuz')
    assert h.index.equals(pd.date_range(h.index.min(),h.index.max()))
    h['tankers7']=h.n_tanker.rolling(7).mean()
    ref=h.n_tanker.shift(7).rolling(28).mean().replace(0,np.nan)
    h['traffic_gap_pct']=100*(1-h.tankers7/ref)
    h['low_traffic']=h.traffic_gap_pct.ge(50).astype(float).where(h.traffic_gap_pct.notna())
    daily=r.join(h,how='outer').reindex(dates-pd.Timedelta(days=2))
    daily['utc_day']=daily.index
    daily.index=dates
    w=get('weekly').reset_index().sort_values('date')
    w['issue']=pd.to_datetime(w.issue)
    assert (w.issue>w.date).all()
    w['stock_change']=w.WCESTUS1.diff().where(w.date.diff().eq(pd.Timedelta('7D')))
    w=w.drop_duplicates('issue',keep='last').rename(columns={'date':'week_end'})
    f=prior(dates,w[['week_end','issue','WCESTUS1','WCRFPUS2','WCREXUS2','stock_change']],'issue')
    f['issue_age']=(f.index-f.issue).dt.days
    f.loc[f.issue_age>14,['WCESTUS1','WCRFPUS2','WCREXUS2','stock_change']]=np.nan
    dollar=get('dollar','day')[['observed','issue','abs_move_pct','age_days']].add_prefix('usd_')
    assert (pd.to_datetime(dollar.usd_issue)<dollar.index).all()
    return daily.join(f).join(dollar)
def vif(X,block):
    """Intercept-inclusive auxiliary regressions. Return unstable columns explicitly."""
    z=X.dropna()
    rows=[]
    for k in X:
        if len(z)<max(50,5*len(X.columns)):
            rows.append([block,k,len(z),None,'insufficient']);continue
        y=z[k]-z[k].mean()
        if (y@y)<1e-16:
            rows.append([block,k,len(z),None,'constant']);continue
        v=z.drop(columns=k)
        v=(v-v.mean())/v.std().replace(0,1)
        residual=y.to_numpy()-v.to_numpy()@np.linalg.lstsq(v,y,rcond=None)[0]
        ratio=(residual@residual)/(y@y)
        value=1/ratio if ratio>1e-12 else None
        rows.append([block,k,len(z),value,'dependent' if value is None else 'review' if value>=5 else 'ok'])
    return pd.DataFrame(rows,columns=['block','feature','n','vif','status'])
def diagnostics(own_features,cross):
    """Check feature overlap and collinearity before fitting the models."""
    a=own_features[own_features.market.eq('Brent')].drop(columns='market').join(cross.add_prefix('pair_'))
    a=a[a.index.year<=2023]
    blocks={'history':['abs1','abs5','abs22'],'volatility':['abs1','abs5','abs22','sd5','sd22','rv22','up22','down22','draw22'],
            'directional':['abs1','abs5','abs22','up22','down22','draw22'],
            'cross_market':['abs1','pair_spread','pair_WTI_abs','pair_US10Y_move','pair_USDbroad_move','pair_ZAR_move','pair_USDKES_move']}
    return pd.concat([vif(a[cols],name) for name,cols in blocks.items()],ignore_index=True)
