"""Independent checks of archived paths, row directions, support, and the Markov filter."""
from pathlib import Path as _Path
import sys as _sys
_sys.path.append(str(_Path(__file__).resolve().parents[1] / "09_transmission/src"))
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import norm
from statsmodels.stats.multitest import multipletests
sys.path.insert(0,'src')
from markets import load
from weekly import PANELS
def check(folder,sp):
    """Check the calculated results against independent identities or reference fits."""
    def get(file):
        """Read the named observations from the relevant input or results files."""
        return pd.read_csv(folder/(file+'.csv'))
    d=load(sp)
    p=get('markov_fit').set_index('parameter').value
    tr=np.array([p['p[0->0]'],p['p[1->0]']])
    mu=p[['const[0]','const[1]']].to_numpy()
    sd=np.sqrt(p[['sigma2[0]','sigma2[1]']].to_numpy())
    last=tr[1]/(1+tr[1]-tr[0])
    m=get('markov')
    states=[]
    for v in np.log1p(m.move):
        prior=np.dot([last,1-last],tr)
        f=np.array([prior,1-prior])*norm.pdf(v,mu,sd)
        last=f[0]/f.sum()
        states.append((f/f.sum())[mu.argmax()])
    assert np.allclose(states,m.probability,atol=1e-10)
    edges=get('edges')
    assert np.allclose(edges.groupby(['panel','spec','state','horizon','receiver']).share.sum(),100)
    nets=get('networks');pairs=get('week_pairs')
    assert (pd.to_datetime(pairs.next)-pd.to_datetime(pairs.origin)).dt.days.eq(7).all()
    assert not pairs.duplicated(['panel','origin']).any()
    assert nets.query("status=='ok'").radius.lt(1).all()
    for (panel,state),g in pairs.groupby(['panel','state']):
        names=PANELS[panel].split()
        # Rebuild the conditional VAR without standardisation, using the scale invariance of generalised shares.
        weekly=pd.DataFrame({k:d[k]['abs'].groupby(d[k].index.to_period('W-FRI')).mean() for k in names})
        x=weekly.loc[pd.PeriodIndex(g.origin,freq='W-FRI')].to_numpy()
        y=weekly.loc[pd.PeriodIndex(g.next,freq='W-FRI')].to_numpy()
        x-=x.mean(0);y-=y.mean(0)
        a=np.linalg.solve(x.T@x,x.T@y).T
        s=np.cov((y-x@a.T).T)
        for h in [1,4,8]:
            psi=[np.linalg.matrix_power(a,i) for i in range(h)]
            var=sum(c@s@c.T for c in psi)
            raw=np.array([[sum((c@s)[i,j]**2 for c in psi)/s[j,j]/var[i,i] for j in range(len(names))] for i in range(len(names))])
            expect=raw/raw.sum(1)[:,None]*100
            v=edges.query("panel==@panel & spec=='main' & state==@state & horizon==@h")
            actual=v.pivot(index='receiver',columns='source',values='share').loc[names,names].to_numpy()
            assert np.allclose(expect,actual,atol=1e-8)
            row=nets.query("panel==@panel & spec=='main' & state==@state & horizon==@h").iloc[0]
            assert row.pairs==len(g) and np.isclose(row.net,expect[1:,0].sum()-expect[0,1:].sum())
    t=get('tails')
    assert t.loc[~t.enough,'excess_pp'].isna().all()
    assert t.enough.equals((t.high>=10)&(t.other>=10))
    assert get('archive').date.is_unique and not get('archive').strict_ok.any()
    if not (folder/'schedule.csv').exists():
        print('Weekly checks passed. No daily scores supplied.');return
    s=get('schedule')
    assert (s.anchor<s.end).all() and (s.edition<s.anchor).all() and (s.oil_date<=s.edition).all()
    f=get('fits').query('accepted')
    assert (f.train>=252).all() and (f.covered>=100).all() and (f.last_label<f.ref).all()
    z=get('predictions')
    assert not z.market.eq('SP500').any()
    assert np.allclose(abs(z.y-z.base)-abs(z.y-z.additive),z.gain)
    q=get('inference')
    for _,g in q.query("market!='Brent'").groupby(['year','test','model','block']):
        ps=np.r_[g.p.fillna(1),np.ones(5-len(g))]
        assert np.allclose(multipletests(ps,method='holm')[1][:len(g)],g.holm.fillna(1))
    for row in q.query("market!='SP500' & test=='contrast' & block==5").itertuples():
        u=z[(z.market==row.market)&(z.end.str.startswith(str(row.year)))&z.quiet.eq(0)]
        assert np.isclose(u[u.low==1].gain.mean()-u[u.low==0].gain.mean(),row.estimate)
    if (folder/"kes_summary.csv").exists():
        ks=get("kes_diagnostic")
        prior=d["USDKES"]["abs"].dropna().rolling(22).median()
        med=prior.reindex(pd.to_datetime(ks.anchor)-pd.Timedelta(days=1),method="ffill")
        assert np.allclose(med,ks["median"])
        for row in get("kes_summary").itertuples():
            a=ks[ks.end.str.startswith(str(row.year))]
            assert len(a)==row.n and np.isclose(abs(a.y-a[row.comparison]).mean(),row.comparison_mae)
            assert np.isclose(abs(a.y-a.full).mean(),row.full_mae)
    print('Passed Markov filter, weekly shares, pairs, tail counts, forecast clocks, contrast and Holm tests.')
if __name__=='__main__':check(Path(sys.argv[1]),sys.argv[2] if len(sys.argv)>2 else None)
