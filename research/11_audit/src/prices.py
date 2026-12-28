"""Replay the price information set, H1 and selected XGBoost fits."""
import pandas as pd
import numpy as np
import json
from pathlib import Path
from scipy.linalg import lstsq
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor
def read(n,**kw):
    """Read the requested input table with its recorded column names."""
    return pd.read_csv('input/'+n+'.csv',**kw)
def vintage():
    """Reconstruct the dated Brent observations used in the refits."""
    p=read('brent',index_col=0,parse_dates=[0]).value
    e=read('editions',index_col=0,parse_dates=[0,1])
    revisions=read('changes',parse_dates=['date','vintage'])
    assert e.index.is_unique and e.index.is_monotonic_increasing and p.index.equals(pd.bdate_range(*p.index[[0,-1]]))
    delta={k:g.set_index('date').replacement for k,g in revisions.groupby('vintage')}
    rows=[];returns={}
    for v,b in e.iterrows():
        s=p.loc[:b.last_quote].copy()
        if v in delta:s.loc[delta[v].index]=delta[v].to_numpy()
        assert s.count()==b.quotes and s.index.max()<=v
        r=100*(s/s.shift(1)-1)
        returns[v]=r
        ok=r.dropna()
        if len(ok)<66:continue
        y=ok.values;z=abs(y)
        ew=np.mean(y[:22]**2)
        for a in y[22:]:ew=ew*.94+.06*a*a
        ret=lambda k:100*(np.prod(1+y[-k:]/100)-1)
        px=s.dropna().tail(22)
        rows.append([v,ok.index[-1],z[-1],z[-5:].mean(),z[-22:].mean(),z[-66:].mean(),np.median(z[-22:]),np.std(y[-22:],ddof=1),np.sqrt(ew),
                     np.sqrt(np.mean(np.minimum(y[-22:],0)**2)),z[-22:].max(),y[-1],ret(5),ret(22),100*(px.iloc[-1]/px.max()-1),np.median(z[-5:]),np.median(z[-66:]),np.median(z)])
    cols='abs1 mean5 mean22 mean66 median22 sd22 ewma down22 peak22 return1 return5 return22 draw22'.split()
    a=pd.DataFrame(rows,columns=['vintage','last']+cols+['median5','median66','expanding'])
    x=pd.merge_asof(pd.DataFrame({'date':p.index}),a,left_on='date',right_on='vintage',allow_exact_matches=False).dropna().set_index('date')
    x['end']=x.index+pd.offsets.BDay()
    x['age']=(x.index-x['last']).dt.days
    x['horizon']=[np.busday_count(l.date(),h.date()) for l,h in zip(x['last'],x.end)]
    x['target']=x.end.map(abs(100*(p/p.shift()-1)))
    assert (x.vintage<x.index).all() and (x['last']<=x.vintage).all()
    return x,returns,cols+['age','horizon']
def ridge(train,test,cols):
    """Fit a ridge regression using training-sample scaling and predict the holdout rows."""
    # Augment the design with identity rows. The centred intercept remains unpenalised.
    X=train[cols].to_numpy(float);avg=X.mean(0);sd=X.std(0);sd[sd==0]=1
    b=lstsq(np.vstack([(X-avg)/sd,np.eye(len(cols))]),np.r_[train.y-train.y.mean(),np.zeros(len(cols))])[0]
    return np.maximum(0,train.y.mean()+(test[cols].to_numpy(float)-avg)/sd@b)
def replay(out):
    """Refit the price forecasts from the frozen inputs and compare them with the saved paths."""
    x,releases,cols=vintage()
    f=read('ml_predictions',index_col='date',parse_dates=['date','end','last','vintage','fit_date','fit_end','fit_vintage'])
    f0=read('features',index_col='date',parse_dates=['date','end'])
    earlier=f0[(f0.index.year>=2024)&f0.target_ok&~f0.purged]
    assert earlier.index.equals(f.index) and np.allclose(f.target,earlier.target)
    u=x.loc[f.index]
    for c in ['end','vintage','last','age','horizon']:assert (u[c]==f[c]).all(),c
    assert np.allclose(f.target,u.target) and np.allclose(f.Median22,u.median22)
    assert (f.fit_end<=f.fit_vintage).all() and (f.fit_vintage<f.fit_date).all() and (f.fit_date<=f.index).all()
    v=read('ml_validation_paths',index_col='date',parse_dates=['date'])
    assert v.index.equals(f.loc[:'2025'].index)
    cfg=json.loads(Path('input/ml_selection.json').read_text())
    loss=v.sub(f.loc[v.index,'target'],axis=0).abs().mean()
    for m,value in cfg['selected'].items():
        best=loss[[j for j in loss.index if j.split('_')[0]==m]].idxmin()
        assert float(best.split('_')[-1])==value
        assert np.allclose(v[best],f.loc[v.index,m])
    assert loss.idxmin().split('_')[0]==cfg['leading_learner']=='XGBoost'
    assert np.allclose((f.XGBoost+f.GARCH)/2,f.Hybrid)
    issues=read('nlp8_issues',parse_dates=['anchor','date']).set_index('anchor')
    assert (issues.index-issues.date).dt.days.eq(1).all() and not issues.strict_ok.any()
    assert issues.index.equals(pd.bdate_range(*issues.index[[0,-1]]))
    b=issues[['date','tone','quiet','log_count']].rename(columns={'date':'issue_date'})
    b.loc[b.quiet==1,'tone']=0
    months=[];h1=[];pred=[]
    for ref,group in f.groupby('fit_date'):
        edition=max(d for d in releases if d<ref)
        z=x[x.end<ref].copy()
        z['y']=z.end.map(releases[edition].abs())
        z=z[z.y.notna()&~((z.index.year>=2023)&(z.end.dt.year!=z.index.year))]
        assert z.end.max()==group.fit_end.iloc[0] and edition==group.fit_vintage.iloc[0]
        a=x.loc[group.index]
        sc=StandardScaler().fit(z[cols])
        model=XGBRegressor(n_estimators=65,learning_rate=.05,min_child_weight=10,tree_method='hist',n_jobs=1,random_state=2026,max_depth=4)
        pred.extend(np.maximum(0,np.expm1(model.fit(sc.transform(z[cols]),np.log1p(z.y)).predict(sc.transform(a[cols])))))
        for lag in (0,1,2,5):
            signal=b.shift(lag).dropna()
            assert (signal.issue_date<signal.index).all()
            t=z.join(signal,how='inner')
            test=a.join(signal,how='inner').copy()
            assert len(t)>=252 and t.quiet.eq(0).sum()>=100
            fields=['abs1','mean5','mean22','quiet','log_count']
            test['base']=ridge(t,test,fields)
            test['tone_model']=ridge(t,test,fields+['tone'])
            test['lag']=lag
            h1.append(test[['end','issue_date','target','base','tone_model','lag']])
            months.append([ref,edition,z.end.max(),len(z),lag,len(t),len(test),test.issue_date.max()])
    diff=abs(f.XGBoost-np.array(pred))
    print('XGB max diff',diff.max(),flush=True)
    assert diff.max()<1e-5
    n=pd.concat(h1).rename_axis('date')
    orig=read('nlp8_predictions',index_col='date',parse_dates=['date']).query("method=='ridge'")
    for lag in (0,1):
        old=orig[orig.delay==lag];new=n[n.lag==lag]
        assert old.index.equals(new.index)
        assert np.allclose(old.volume,new.base,atol=1e-9) and np.allclose(old.document,new.tone_model,atol=1e-9)
    n.to_csv(out/'news_replay.csv')
    pd.DataFrame(months,columns='ref edition last_label price_n issue_delay news_train_n scored last_issue'.split()).to_csv(out/'refits.csv',index=False)
    q=f[['end','target','Median22','XGBoost','ARCH','GARCH','Hybrid','ExtraTrees','age']].join(u[['median5','median66','expanding']])
    q['refitted_xgb']=pred
    q=q.join(n[n.lag==0][['base','tone_model']])
    q.to_csv(out/'price_paths.csv')
    print('Reconciled',len(f),'dates and',len(n[n.lag==0]),'news dates.')
