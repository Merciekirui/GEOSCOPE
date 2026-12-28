import numpy as np
import pandas as pd
from scipy.stats import norm
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.sandwich_covariance import S_hac_simple
from prices import read
def holm(p):
    """Adjust a family of probabilities by Holm’s step-down procedure in the original order."""
    return multipletests(p,method='holm')[1]
def recalc(out):
    """Recalculate model scores from stored forecasts and compare the recorded values."""
    bm=read('bench_forecasts');ml=read('ml_predictions')
    assert bm.query("clock=='archive'").date.tolist()==ml.date.tolist()
    for c in ['Median22','ARCH','GARCH','HAR','EWMA','target']:
        assert np.allclose(bm.query("clock=='archive'")[c],ml[c])
    subs=set(bm.query("clock=='prior'&consecutive").date)
    records=[]
    for mode,frame in [('bench',bm),('ml',ml)]:
        scores=read(mode+'_scores',dtype={'period':str})
        tests=read(mode+'_dm',dtype={'period':str}).rename(columns={'loss':'metric'})
        if mode=='ml':
            frame=frame.assign(clock='ML')
            scores['clock']='ML';tests['clock']='ML'
        else:tests['reference']='Median22'
        for (clock,period),group in scores.groupby(['clock','period']):
            g=frame[frame.clock==clock]
            date=g.end
            case=date.str.startswith('2026')
            match=g.date.isin(subs)
            masks={'all':date.notna(),'validation':~case,'before':case&(date<'2026-02-28'),
                   'disruption':date.between('2026-02-28','2026-03-31'),'later':date>='2026-04-01',
                   'full22':match,'full22_2026':match&case,'complete22':match&case,
                   'without_March':case&~date.str.startswith('2026-03')}
            z=g[masks.get(period,date.str.startswith(period))]
            assert group.n.eq(len(z)).all() and z.date.is_unique and z.date.is_monotonic_increasing
            losses={}
            for row in group.itertuples():
                m=row.model;y=z.target.to_numpy()
                e=z[m].to_numpy()-y
                v=z[m+'_v'].to_numpy() if m+'_v' in z else np.clip(np.square(z[m].to_numpy())*np.pi/2,.0001,None)
                assert np.isfinite(v).all() and (v>0).all()
                loss={'MAE':abs(e),'MSE':np.square(e),'QLIKE':np.log(v)+np.square(y)/v}
                losses[m]=loss
                calc=np.array([loss['MAE'].mean(),np.sqrt(loss['MSE'].mean()),loss['QLIKE'].mean()])
                reported=np.array([row.MAE,row.RMSE,row.QLIKE])
                assert np.allclose(calc,reported,rtol=1e-7,atol=1e-8)
                records.append([mode,clock,period,m,len(y),*calc,max(abs(calc-reported))])
            part=tests[(tests.clock==clock)&(tests.period==period)]
            for (ref,metric,lag),t in part.groupby(['reference','metric','lags']):
                ps=[]
                for row in t.itertuples():
                    diff=losses[row.model][metric]-losses[ref][metric]
                    se=float(np.sqrt(S_hac_simple(diff-diff.mean(),nlags=int(lag))[0,0])/len(diff))
                    stat=diff.mean()/se
                    ps.append(2*norm.sf(abs(stat)))
                    assert np.allclose([se,stat,ps[-1]],[row.se,row.DM,row.p],rtol=1e-6,atol=1e-7),(row,se,stat)
                assert np.allclose(holm(ps),t.holm,rtol=1e-6,atol=1e-7)
        print(mode,len(scores),'score rows',len(tests),'DM tests verified',flush=True)
    pd.DataFrame(records,columns='release clock period model n MAE RMSE QLIKE max_delta'.split()).to_csv(out/'recalculated.csv',index=False)
def stress(out):
    """Repeat the model ranking on subsamples to identify sensitivity to extreme dates."""
    p=pd.read_csv(out/'price_paths.csv',parse_dates=['end','date'])
    p['year']=p.end.dt.year
    cols=['Median22','median5','median66','expanding','XGBoost','ARCH','GARCH','Hybrid','ExtraTrees','base','tone_model']
    rows=[];path=[]
    for year,w in p.groupby('year'):
        samples={'all':w,'common':w.dropna(subset=['base'])}
        if year==2026:
            samples.update({'omit_March':w[w.end.dt.month!=3],'omit_peak':w[~w.end.between('2026-03-02','2026-03-06')],
                'omit_max':w[w.target<w.target.max()],'age_7plus':w[w.age>=7],'age_under7':w[w.age<7]})
            for q,k in w.groupby(w.end.dt.quarter):samples['Q'+str(q)]=k
            for q,k in w.groupby(w.end.dt.month):samples['month'+str(q).zfill(2)]=k
        for scope,s in samples.items():
            for c in cols:
                if s[c].isna().any():continue
                err=s.target-s[c]
                m=abs(err).mean();r=abs(s.target-s.Median22).mean()
                rows.append([year,scope,c,len(err),m,np.mean(err**2)**.5,err.mean(),100*(1-m/r)])
    for c in ['XGBoost','ARCH','tone_model','median5']:
        a=p.dropna(subset=[c]).copy()
        ref='base' if c=='tone_model' else 'Median22'
        base=abs(a.target-a[ref]);gain=base-abs(a.target-a[c])
        for yr,q in a.groupby('year'):
            h=gain.loc[q.index]
            for dt,s in h.groupby(q.end.dt.to_period('M')):
                path.append([yr,dt,c,ref,len(s),s.sum(),s.mean(),int(s.sum()>0)])
    pd.DataFrame(rows,columns='year sample model n MAE RMSE mean_underprediction gain_vs_median22_pct'.split()).to_csv(out/'stability.csv',index=False)
    pd.DataFrame(path,columns='year month model reference n total_gain mean_gain won'.split()).to_csv(out/'months.csv',index=False)
    z=pd.read_csv(out/'news_replay.csv',parse_dates=['date'])
    ix=z.groupby('date').size(); common=ix[ix==4].index
    rows=[]
    for (yr,lag),g in z[z.date.isin(common)].groupby([z.date.dt.year,'lag']):
        b=abs(g.target-g.base);a=abs(g.target-g.tone_model)
        rows.append([yr,lag,len(g),b.mean(),a.mean(),100*(1-a.mean()/b.mean())])
    pd.DataFrame(rows,columns='year delay n baseline tone gain_pct'.split()).to_csv(out/'delays.csv',index=False)
