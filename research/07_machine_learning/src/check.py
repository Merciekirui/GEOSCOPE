"""Independent reconciliation, including re-estimation after a future-price intervention."""
from pathlib import Path
import sys,hashlib,json,statistics
from panel import Archive,reference,match,FEATURES,SEQ
from evaluation import REFS,holm,dm
import pandas as pd
import numpy as np

def unit():
    """Check the calculations on small examples that need no provider data."""
    assert np.allclose(holm([.03,.02,.2,.01]),[.06,.06,.2,.04])
    assert dm(np.array([-1.,1.,-2.,2.]),1)[2]==1
    from panel import signals
    x=np.tile([1.,-2.,3.],22)
    a=signals(x,np.arange(1.,67.))
    assert np.isclose(a[2],statistics.mean(abs(x[-22:])))
    assert a[4]==statistics.median(abs(x[-22:]))
    assert a[-1]==0
    print('Synthetic checks passed')

def check(path):
    """Check the calculated results against independent identities or reference fits."""
    out=Path(path)
    if Path('inputs.sha256').exists():
        for line in Path('inputs.sha256').read_text().splitlines():
            digest,filename=line.split('  ')
            assert hashlib.sha256(Path(filename).read_bytes()).hexdigest()==digest,filename
    db=Archive()
    a=reference()
    x=pd.read_csv(out/'design.csv',parse_dates=['date','last','vintage','end']).set_index('date')
    match(db,x,a)
    f=pd.read_csv(out/'predictions.csv',parse_dates=['date','end','last','vintage','fit_date','fit_vintage','fit_end']).set_index('date')
    assert f.index.equals(a.index) and f.end.equals(a.end)
    for k in a.columns.intersection(f.columns):
        if pd.api.types.is_numeric_dtype(a[k]):assert np.allclose(a[k],f[k]),k
        else:assert a[k].equals(f[k]),k
    assert (f.fit_vintage<f.fit_date).all() and (f.fit_end<=f.fit_vintage).all()
    assert (f.fit_date<=f.index).all() and (f.vintage<f.index).all()
    assert (x['last']<=x.vintage).all() and (x.vintage<x.index).all()
    assert x.vintage.tolist()==[db.e.index[db.e.index<d][-1] for d in x.index]
    assert np.isfinite(f.loc[:,'OLS':]).all().all() and (f.loc[:,'OLS':]>=0).all().all()
    fits=pd.read_csv(out/'fits.csv',parse_dates=['train_last_end','edition','refit','eval_first'])
    assert len(fits)==36 and fits.n_eval.sum()==738
    assert (fits.train_last_end<=fits.edition).all() and (fits.edition<fits.refit).all()
    for row in fits.itertuples():
        px,_=db.snapshot(row.edition)
        v=(px.diff()/px.shift()*100).dropna()
        anchors=x[x.end.isin(v.index)]
        anchors=anchors[~((anchors.index.year!=anchors.end.dt.year)&(anchors.index.year>=2023))]
        assert len(anchors)==row.n_train and anchors.end.max()==row.train_last_end
    conf=json.loads((out/'selection.json').read_text())
    winner=conf['leading_learner']
    settings=conf['selected']
    cand=pd.read_csv(out/'validation_paths.csv',index_col=0,parse_dates=[0])
    assert cand.index.equals(f.loc[:'2025'].index) and len(cand.columns)==21
    errs=cand.sub(f.target.loc[:'2025'],axis=0).abs().mean()
    for m,p in settings.items():
        key=f'{m}_{float(p)}'
        assert np.allclose(cand[key],f.loc[:'2025',m])
        assert np.isclose(errs[key],min(errs.filter(like=m+'_')))
    assert errs[f'{winner}_{float(settings[winner])}']==min(errs)
    assert np.allclose(f.Hybrid,(f.GARCH+f[winner])/2)
    scores=pd.read_csv(out/'scores.csv',dtype={'period':str})
    for period,z in [('validation',f.loc[:'2025']),('2026',f.loc['2026'])]:
        for m in REFS+list(settings)+['Hybrid']:
            u=scores[(scores.period==period)&(scores.model==m)].iloc[0]
            residual=z[m]-z.target
            assert u.n==len(z)
            assert np.isclose(u.MAE,statistics.mean(abs(residual)))
            assert np.isclose(u.RMSE,np.linalg.norm(residual)/np.sqrt(len(z)))
            v=z[m+'_v'] if m in REFS else np.clip((z[m]/np.sqrt(2/np.pi))**2,.0001,None)
            assert np.isclose(u.QLIKE,np.mean(np.log(v)+z.target**2/v))
    phi=pd.read_csv(out/'catboost_shap.csv',index_col=0,parse_dates=[0])
    assert phi.index.equals(f.index)
    logmu=phi.base_log+phi[FEATURES].sum(axis=1)
    assert np.allclose(logmu,phi.pred_log,atol=1e-8) and np.allclose(np.maximum(np.expm1(logmu),0),f.CatBoost)
    print('Reconciled 738 intervals, all 36 training boundaries, candidate selection, losses and SHAP sums')
    # Change every quote from 5 March forward. No history eligible on that date should change.
    from learn import fit_month
    d=pd.Timestamp('2026-03-05')
    db2=Archive()
    db2.p.loc[d:]=db2.p.loc[d:] + np.arange(1,len(db2.p.loc[d:])+1)*11.5
    z=db2.build()
    pd.testing.assert_frame_equal(x.loc[:d],z.loc[:d],check_dtype=False,rtol=1e-8,atol=1e-8)
    ref=f.at[d,'fit_date']
    train,_=db2.training(z,ref)
    res,_=fit_month(train,z.loc[[d]],{m:[p] for m,p in settings.items()})
    for (m,p),val in res.items():
        assert np.isclose(val[0],f.at[d,m],rtol=1e-5,atol=1e-6),m
    print('Re-estimated all 12 learners after changing anchor and future prices. All forecasts unchanged.')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    unit()
    if len(sys.argv)>1 and sys.argv[1]!='--unit':check(sys.argv[1])
