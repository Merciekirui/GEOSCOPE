"""Run synthetic checks alone or reconcile a frozen private replication."""
from pathlib import Path
import json, hashlib,sys,statistics
import pandas as pd
import numpy as np
from scipy.integrate import quad
from scipy.stats import norm
from model import load,history,project,spec,C,walk,MODELS,dm,simple

def unit():
    """Check the calculations on small examples that need no provider data."""
    r=pd.Series(np.tile([.5,1.,-1.,-.5,1.,-4.,.9,2.,.4],50))
    assert np.isclose(simple(r)['Median22'],statistics.median(abs(r.tail(22))))
    stat=dm(np.array([1.,-1.,3.,-3.]),1)
    assert stat[1]==0 and stat[2]==1
    par=pd.Series({'omega':.02,'alpha[1]':.11,'gamma[1]':-.08,'beta[1]':.85})
    # Numerical integration independently checks the Gaussian EGARCH moment.
    integrand=lambda z:np.exp(.02+.85*np.log(3)+.11*(abs(z)-C)-.08*z)*norm.pdf(z)
    assert np.isclose(quad(integrand,-15,15)[0],project('EGARCH',par,3.,2))
    for name,params in [('GJR',[.1,.07,.10,.8]),('GARCH',[.1,.09,.86]),('ARCH',[.4,.34])]:
        fitted=spec(name,r).fix(np.array(params))
        v=fitted.forecast(horizon=11).variance.iloc[-1].to_numpy()
        assert np.allclose(v,[project(name,fitted.params,v[0],k) for k in range(1,12)])
    print('Synthetic checks passed')

def verify(out):
    """Validate the recorded outputs against the expected sample and arithmetic."""
    out=Path(out)
    p,ed,diff,t=load()
    f=pd.read_csv(out/'forecasts.csv',parse_dates=['date','end','last','vintage','fit_date','fit_end'])
    scores=pd.read_csv(out/'scores.csv',dtype={'period':str})
    assert t.date.is_unique and len(t)==738 and len(f)==1476
    assert (f.fit_end<f.fit_date).all() and (f.fit_date<=f.date).all()
    assert (f['last']<f.date).all() and (f.date<f.end).all()
    assert f[MODELS].ge(0).all().all() and np.isfinite(f[MODELS]).all().all()
    assert f[[m+'_v' for m in MODELS]].ge(.0001).all().all()
    assert pd.read_csv(out/'fits.csv').status.eq(0).all()
    for clock,u in f.groupby('clock'):
        assert u.date.tolist()==t.date.tolist() and u.end.tolist()==t.end.tolist()
        for row in u.itertuples():
            expected=100*abs(p[row.end]-p[row.date])/p[row.date]
            assert abs(row.target-expected)<1e-8
            cutoff=row.date-pd.Timedelta(days=1)
            q=p.loc[:cutoff]
            if clock=='archive':
                assert row.vintage==ed.loc[:cutoff].index[-1]
                q=q.loc[:ed.loc[row.vintage,'last_quote']].copy()
                for change in diff[diff.vintage==row.vintage].itertuples():q.loc[change.date]=change.replacement
            moves=((q-q.shift())/q.shift()).abs().dropna()*100
            assert moves.index[-1]==row.last
            assert abs(statistics.median(moves.tail(22))-row.Median22)<1e-8
        for year in [2024,2025,2026]:
            z=u[u.end.dt.year==year]
            for m in MODELS:
                err=(z[m]-z.target).values
                h=z[m+'_v'].values
                s=scores.query('period==@year_str and model==@m and clock==@clock',local_dict={'year_str':str(year),'m':m,'clock':clock}).iloc[0]
                assert s.n==len(z)
                assert np.allclose([statistics.mean(abs(err)),np.sqrt(statistics.mean(err*err)),
                        np.mean(np.log(h)+z.target.values**2/h)],[s.MAE,s.RMSE,s.QLIKE],rtol=1e-8)
    # Perturb both the anchor and all future prices and outcomes. All forecasts must stand.
    subset=t.loc[t.date.between('2026-03-05','2026-03-05')].copy()
    assert len(subset)==1
    d=subset.date.iloc[0]
    altered=p.copy()
    altered.loc[d:]=np.arange(1,len(altered.loc[d:])+1)*17.
    subset['target']=777.
    trial,_=walk(altered,ed,diff,subset)
    assert np.allclose(trial[MODELS],f.loc[f.date==d,MODELS],atol=1e-7,rtol=1e-6)
    print('Every target, edition choice and median reconciled. Annual scores and perturbation passed.')

def compare(left,right):
    """Check corresponding records from two inputs for discrepancies."""
    for p in sorted(Path(left).glob('*.csv')):
        q=Path(right)/p.name
        pd.testing.assert_frame_equal(pd.read_csv(p),pd.read_csv(q),check_exact=False,rtol=1e-6,atol=1e-8)
        print(p.name,'agrees')
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Run without -O')
    unit()
    if len(sys.argv)>1 and sys.argv[1]!='--unit':
        if Path('inputs.sha256').exists():
            for line in Path('inputs.sha256').read_text().splitlines():
                key,path=line.split('  ')
                assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==key,path
        verify(sys.argv[1])
        if len(sys.argv)>2:compare(sys.argv[1],sys.argv[2])
