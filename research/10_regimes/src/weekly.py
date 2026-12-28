"""Weekly, retrospective analysis. The networks are distinct from daily forecast tests."""
from pathlib import Path as _Path
import sys as _sys
_sys.path.append(str(_Path(__file__).resolve().parents[2] / "09_transmission/src"))
import numpy as np
import pandas as pd
from statsmodels.tsa.regime_switching.markov_regression import MarkovRegression
from network import shares
PANELS={'Core':'Brent SP500 NASI USDKES US10Y','Six':'Brent SP500 NASI USDKES US10Y Gold',
        'Kenya':'Brent NASI USDKES US10Y','Extended':'Brent USDKES US10Y ZAR INR EUR JPY WTI'}
def markov(w,out):
    """Fit a two-state model to weekly Brent movements and filter the evaluation period."""
    z=np.log1p(w.loc['2015-01-09':'2026-12-18','Brent'])
    assert z.notna().all()
    tr=z.loc[:'2025']
    np.random.seed(2026)
    def model(x):
        """Specify a two-state regression with a separate intercept and variance for each state."""
        return MarkovRegression(x,k_regimes=2,trend='c',switching_variance=True)
    fit=model(tr).fit(search_reps=8,em_iter=10,maxiter=500,disp=False)
    assert fit.mle_retvals['converged']
    mu=fit.params[['const[0]','const[1]']].to_numpy()
    hi=mu.argmax()
    a=model(z).filter(fit.params).filtered_marginal_probabilities[hi]
    assert np.allclose(a.loc[:'2025'],fit.filtered_marginal_probabilities[hi])
    assert a.between(0,1).all()
    pd.DataFrame({'parameter':fit.params.index,'value':fit.params.values}).to_csv(out/'markov_fit.csv',index=False)
    r=pd.DataFrame({'move':np.expm1(z),'probability':a,'high':a>=.5})
    r['sample']=np.where(r.index.year==2026,'case','fit')
    r.to_csv(out/'markov.csv',index_label='end')
    return r
def paired(W,n,begin):
    """Form adjacent weekly pairs before splitting the sample so gaps cannot become lags."""
    # Form the one-week pairs before any selection. This avoids inventing lags across gaps.
    x=W[n].loc[begin:]
    y=x.shift(-1)
    keep=x.notna().all(axis=1)&y.notna().all(axis=1)
    return x[keep],y[keep]
def conditional(x,y,cap=False):
    """Fit the state-specific system on eligible pairs with optional upper-tail capping."""
    if len(x)<40:raise ValueError('support')
    z=np.vstack([x,y])
    if cap:z=np.minimum(z,np.quantile(z,.95,axis=0))
    if (z.std(0)==0).any():raise ValueError('constant')
    z=(z-z.mean(0))/z.std(0)
    X=np.column_stack([np.ones(len(x)),z[:len(x)]])
    Y=z[len(x):]
    b,_,rank,_=np.linalg.lstsq(X,Y,rcond=None)
    if rank!=X.shape[1]:raise ValueError('rank')
    a=b[1:].T
    radius=max(abs(np.linalg.eigvals(a)))
    if radius>=1:raise ValueError('unstable')
    u=Y-X@b
    s=u.T@u/(len(X)-rank)
    if np.linalg.eigvalsh(s).min()<=1e-12:raise ValueError('covariance')
    return a,s,radius
def analyse(data,out):
    """Compare the weekly systems across sentiment definitions and horizons."""
    w=pd.DataFrame({k:v['abs'].resample('W-FRI').mean().loc[:v.index.max()] for k,v in data.items()}).loc[:'2026-12-18']
    assert (w.index.to_series().diff().dropna()==pd.Timedelta(days=7)).all()
    r=markov(w,out)
    news=pd.read_csv('input/issues.csv',parse_dates=['anchor']).set_index('anchor')
    n=news[['tone','finbert']].resample('W-FRI').mean()
    n['issues']=news.status.eq('ok').resample('W-FRI').sum()
    n['covered']=news.tone.resample('W-FRI').count()
    n=n.loc[:'2026-12-18'].copy()
    n['eligible']=(n.issues>=4)&(n.covered>=2)
    for tag in ['tone','finbert']:
        cut=n.loc[:'2023'].query('eligible')[tag].median()
        n[tag+'_cut']=cut
        n[tag+'_state']=np.where(n.eligible,np.where(n[tag]<=cut,'lower','higher'),'gap')
    n.join(r).to_csv(out/'week_states.csv',index_label='end')
    stats=[];edges=[];tails=[];drop=[];pairs=[]
    for pn,m in PANELS.items():
        names=m.split()
        if not set(names)<=set(w):continue
        x,y=paired(w,names,'2024' if pn=='Six' else '2022')
        for spec,tag,cap in [('main','tone',False),('cap95','tone',True),('headlines','finbert',False)]:
            for state in ['lower','higher']:
                idx=x.index[n[tag+'_state'].reindex(x.index)==state]
                xx=x.loc[idx];yy=y.loc[idx]
                if spec=='main':
                    pairs.extend([pn,state,d,d+pd.Timedelta(days=7)] for d in idx)
                prefix=[pn,spec,state,len(idx),idx.min(),idx.max()+pd.Timedelta(days=7)]
                try:a,s,radius=conditional(xx,yy,cap)
                except ValueError as e:
                    stats.append(prefix+[str(e)]+[None]*6)
                    continue
                for h in [1,4,8]:
                    v=shares(a,s,h)
                    assert np.allclose(v.sum(axis=1),100)
                    outward=v[1:,0].sum();inward=v[0,1:].sum()
                    stats.append(prefix+['ok',h,radius,outward,inward,outward-inward,100-np.diag(v).mean()])
                    edges.extend([pn,spec,state,h,source,receiver,v[i,j]] for i,receiver in enumerate(names) for j,source in enumerate(names))
                if spec!='main':continue
                # Remove every pair touching the omitted quarter to retain the lag definition.
                for q in pd.period_range(x.index.min(),x.index.max()+pd.Timedelta(days=7),freq='Q'):
                    keep=(idx.to_period('Q')!=q)&((idx+pd.Timedelta(days=7)).to_period('Q')!=q)
                    try:
                        a,s,_=conditional(xx[keep],yy[keep])
                        v=shares(a,s,4)
                        drop.append([pn,state,q,keep.sum(),'ok',v[1:,0].sum()-v[0,1:].sum()])
                    except ValueError as e:drop.append([pn,state,q,keep.sum(),str(e),None])
        if pn=='Six':continue
        cut=w.loc['2022':'2023',names].quantile(.9)
        for state in ['pooled','lower','higher']:
            idx=x.index[x.index.year>=2024]
            if state!='pooled':idx=idx[n.tone_state.reindex(idx)==state]
            for source in names:
                high=x.loc[idx,source]>cut[source]
                for receiver in names:
                    if receiver==source:continue
                    dest=y.loc[idx,receiver]>cut[receiver]
                    yes=int(high.sum());no=int((~high).sum())
                    ok=min(yes,no)>=10
                    a=dest[high].mean() if ok else np.nan
                    b=dest[~high].mean() if ok else np.nan
                    tails.append([pn,state,source,receiver,len(idx),yes,no,(high&dest).sum(),(~high&dest).sum(),ok,a,b,100*(a-b)])
    for name,rows,cols in [('networks',stats,'panel spec state pairs first last status horizon radius outward inward net total'),
        ('edges',edges,'panel spec state horizon source receiver share'),('tails',tails,'panel state source receiver n high other joint joint_other enough conditional reference excess_pp'),
        ('omit_quarter',drop,'panel state quarter pairs status net'),('week_pairs',pairs,'panel state origin next')]:
        pd.DataFrame(rows,columns=cols.split()).to_csv(out/(name+'.csv'),index=False)
