"""Matched daily GEOSCOPE comparisons. Inputs must already be audited as of each cut-off."""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd

TARGETS=['BRENT','SP500','NASI','USDKES','US10Y','XAUUSD']
TIMES=['cutoff','start','end','label_at','last_input_at']
EXTRA=['common','oil1']
def validate(df):
    """Check market codes, timestamps and eligibility before comparing forecasts."""
    d=df.copy()
    if d.empty or not set(d.market).issubset(TARGETS): raise ValueError('Market code')
    for key in TIMES:
        if not d[key].astype(str).str.contains(r'(?:Z|[+-]\d\d:\d\d)$',regex=True).all():
            raise ValueError('Explicit UTC offset required')
        d[key]=pd.to_datetime(d[key],utc=True,format='mixed')
    if not ((d.last_input_at<d.cutoff)&(d.cutoff<=d.start)&(d.start<d.end)&(d.end<=d.label_at)).all():
        raise ValueError('Information or target time order')
    if d.duplicated(['market','end']).any() or d.duplicated(['market','cutoff']).any():
        raise ValueError('Duplicate session')
    if not d.audited.eq(1).all():raise ValueError('Unverified inputs belong outside the strict panel')
    if not np.isfinite(d[['y','own1','own5','own22','count']]).all().all() or (d[['y','own1','own5','own22','count']]<0).any().any():
        raise ValueError('Invalid magnitude or coverage')
    if (d['count']%1!=0).any() or ((d['count']==0)!=d.tone.isna()).any() or not np.isfinite(d.tone.dropna()).all():
        raise ValueError('A verified zero count requires a blank score and vice versa')
    more=d.loc[d.market!='BRENT',EXTRA]
    if not np.isfinite(more).all().all() or (more<0).any().any():raise ValueError('Missing cross-market inputs')
    d['quiet']=(d['count']==0).astype(float)
    d['volume']=np.log1p(d['count'])
    return d.sort_values(['market','end']).reset_index(drop=True)

def forecast(panel):
    """Fit paired regressions on eligible earlier outcomes and score the same future dates."""
    d=validate(panel)
    out=[]
    for code,g in d.groupby('market'):
        brent=code=='BRENT'
        cols=['own1','own5','own22','volume','quiet']+([] if brent else ['tone','common'])
        addition='tone' if brent else 'oil1'
        # Never train on an outcome that was released after the first cut-off in the month.
        for month,test in g[g.end.dt.year.between(2024,2026)].groupby(lambda i:d.at[i,'end'].strftime('%Y-%m')):
            t0=test.cutoff.min()
            train=g[(g.label_at<t0)&(g.end.dt.year>=2015)]
            if len(train)<252 or train.tone.count()<100:
                raise ValueError(f'{code} {month} needs 252 matured pairs and 100 covered training dates')
            q=train.tone.quantile(.10,interpolation='linear')
            def fit(keys):
                """Fit the selected regression on the current training window."""
                # The quiet flag distinguishes the neutral placeholder from observed neutral coverage.
                X=train[keys].fillna(0.).to_numpy()
                T=test[keys].fillna(0.).to_numpy()
                mu=X.mean(0)
                scale=X.std(0)
                scale[scale==0]=1
                Z=(X-mu)/scale
                y=train.y.to_numpy()
                coef=np.linalg.solve(Z.T@Z+np.eye(len(keys)),Z.T@(y-y.mean()))
                return np.maximum(0.,y.mean()+((T-mu)/scale)@coef)
            out.append(test[['market','cutoff','end','y','tone','quiet']].assign(
                train_n=len(train),latest_label=train.label_at.max(),threshold=q,
                negative=(test.tone<=q)&test.tone.notna(),base=fit(cols),extended=fit(cols+[addition])))
    if not out:raise ValueError('No evaluation dates')
    p=pd.concat(out,ignore_index=True)
    p['gain']=(p.y-p.base).abs()-(p.y-p.extended).abs()
    return p

def interval(g,conditional=False,block=5):
    """Resample paired errors in blocks to estimate uncertainty around a saving."""
    # Resample observations jointly, retaining the group's label and both losses.
    rng=np.random.default_rng(2026)
    n=len(g)
    flags=g.negative.to_numpy()
    v=g.gain.to_numpy()
    def statistic(idx):
        """Compute the average saving or the difference between the two tone groups."""
        if not conditional:return v[idx].mean(axis=1)
        mask=flags[idx]
        a=mask.sum(1)
        with np.errstate(divide='ignore',invalid='ignore'):
            return (v[idx]*mask).sum(1)/a-(v[idx]*~mask).sum(1)/(n-a)
    theta=statistic(np.arange(n)[None,:])[0]
    idx=(rng.integers(n,size=(5000,(n+block-1)//block,1))+np.arange(block)).reshape(5000,-1)[:,:n]%n
    vals=statistic(idx)
    vals=vals[np.isfinite(vals)]
    if len(vals)<4750:return theta,np.nan,np.nan,np.nan
    lo,hi=np.quantile(vals,[.025,.975])
    # Under the null, centre the resampled distribution at zero.
    p=(1+(vals-theta>=theta).sum())/(len(vals)+1)
    return theta,lo,hi,p

def summarise(p,block=5):
    """Report sample sizes and estimates separately for each comparison."""
    rows=[]
    for (m,year),g in p.groupby(['market',p.end.dt.year]):
        for h in (['H1'] if m=='BRENT' else ['H2','H3']):
            cond=h=='H3'
            z=g[g.quiet==0] if cond else g
            n=len(z)
            k=int(z.negative.sum())
            enough=min(k,n-k)>=20 if cond else n>=60
            est,lo,hi,pval=interval(z,cond,block) if enough else (np.nan,)*4
            mae=(z.y-z.base).abs().mean()
            mae2=(z.y-z.extended).abs().mean()
            gain_pct=100*(1-mae2/mae) if mae>0 and not cond else np.nan
            low_gain=z.loc[z.negative,'gain'].mean() if cond else np.nan
            other_gain=z.loc[~z.negative,'gain'].mean() if cond else np.nan
            rows.append([year,h,m,n,k,mae,mae2,gain_pct,low_gain,other_gain,est,lo,hi,pval])
    s=pd.DataFrame(rows,columns='year hypothesis market n low_tone_n base_mae extended_mae gain_pct low_gain other_gain effect lo hi p'.split())
    s['adjusted']=np.nan
    for (_,h),z in s.groupby(['year','hypothesis']):
        # The original five destinations stay in each family, even when some are unavailable.
        size=1 if h=='H1' else 5
        pv=z.p.dropna().sort_values()
        if len(pv):
            s.loc[pv.index,'adjusted']=np.minimum(1,np.maximum.accumulate(pv.values*(size-np.arange(len(pv)))))
    return s

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('csv')
    ap.add_argument('output',type=Path)
    args=ap.parse_args()
    p=forecast(pd.read_csv(args.csv))
    args.output.mkdir(parents=True,exist_ok=False)
    p.to_csv(args.output/'pairs.csv',index=False)
    for block in [5,10]:summarise(p,block).to_csv(args.output/f'scores_{block}.csv',index=False)
