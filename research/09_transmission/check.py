"""Independent numerical checks. Requires statsmodels only for the reference estimates."""
from pathlib import Path
import numpy as np
import pandas as pd
import sys
from statsmodels.tsa.api import VAR
from statsmodels.stats.multitest import multipletests
from statsmodels.api import OLS
sys.path.insert(0,'src')
from network import shares, PANELS
import markets
def check(path,sp):
    """Check the calculated results against independent identities or reference fits."""
    data=markets.load(sp)
    get=lambda name:pd.read_csv(path/(name+'.csv'))
    e=get('edges')
    w=get('windows')
    assert np.allclose(e.groupby(['panel','end','horizon','receiver']).share.sum(),100)
    assert len(get('network'))==3*(w.status=='ok').sum()
    assert (w[w.panel.isin(['Nairobi','Six','ExGold']) & (w.end>'2026-06-26')].status=='incomplete').all()
    assert np.allclose(shares(np.zeros((3,3)),np.diag([1.,2.,5.]),4),100*np.eye(3))
    assert shares(np.array([[0.,0],[.7,0]]),np.eye(2),4)[1,0]>0
    lags=get('lags')
    for (p,d),t in lags.groupby(['panel','end']):
        n=PANELS[p].split()
        x=pd.DataFrame({k:data[k]['abs'].groupby(data[k].index.to_period('W-FRI')).mean() for k in n})
        z=x.loc[:pd.Period(d,'W-FRI')].tail(104)
        assert len(z)==104 and z.notna().all().all()
        a=(z-z.mean())/z.std(ddof=0)
        fit=VAR(a.to_numpy()).fit(1)
        assert fit.is_stable()
        for h in [1,4,8]:
            actual=e[(e.panel==p)&(e.end==d)&(e.horizon==h)].pivot(index='receiver',columns='source',values='share').loc[n,n].to_numpy()
            # Use scalar impulse variances with the full forecast denominator as an independent check.
            S=fit.sigma_u
            psi=fit.ma_rep(h-1)
            v=fit.mse(h)[-1]
            g=np.array([[sum((u@S)[i,j]**2 for u in psi)/S[j,j]/v[i,i] for j in range(len(n))] for i in range(len(n))])
            assert np.allclose(actual,100*g/g.sum(1)[:,None],atol=1e-9)
            assert np.allclose(actual[::-1,::-1],shares(fit.coefs[0][::-1,::-1],S[::-1,::-1],h))
        for i,r in enumerate(n):
            reg=OLS(a.to_numpy()[1:,i],fit.endog_lagged).fit(cov_type='HAC',cov_kwds={'maxlags':4,'use_correction':True})
            assert all(np.isclose(row.se,reg.bse[n.index(row.source)+1]) for row in t[t.receiver==r].itertuples())
        assert np.allclose(multipletests(t.p,method='holm')[1],t.holm)
    t=get('timing')
    assert (t.anchor<t.end).all() and (t.filter(regex='_age$')>0).all().all()
    assert (t.date0_age<t.date1_age).all() and (t.date1_age<t.date5_age).all()
    for k,z in t.groupby('market'):
        assert pd.to_datetime(z.end).max()<=data[k].index.max()
    f=get('fits').query('accepted')
    assert (f.train>=252).all() and (f.covered>=100).all() and (f.last_label<f.ref).all()
    pairs=get('paired')
    assert 'SP500' not in pairs.market.unique()
    assert np.allclose(pairs.gain,abs(pairs.y-pairs.base)-abs(pairs.y-pairs.pred_add))
    scores=get('scores')
    for r in scores.query("spec=='main' and market!='SP500'").itertuples():
        sample=pairs[(pairs.market==r.market)&(pairs.way==r.way)&pairs.end.str.startswith(str(r.year))]
        assert len(sample)==r.n and np.isclose(sample.gain.mean(),r.gain)
        assert np.isclose(100*sample.gain.mean()/sample.error.mean(),r.gain_pct)
    for _,u in get('uncertainty').groupby(['way','year','test','block']):
        ps=np.r_[u.p.fillna(1).values,np.ones(5-len(u))]
        assert np.allclose(multipletests(ps,method='holm')[1][:len(u)],u.holm.fillna(1))
    print('Passed independent VAR, FEVD direction, HAC, Holm, calendar, minimum support and loss checks.')
if __name__=='__main__':check(Path(sys.argv[1]),sys.argv[2] if len(sys.argv)>2 else None)
