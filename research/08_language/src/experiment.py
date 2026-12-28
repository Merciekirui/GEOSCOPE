"""Exploratory fixed-issue study only. H1 requires verified 24-hour windows."""
from pathlib import Path as _Path
import sys as _sys
_sys.path.append(str(_Path(__file__).resolve().parents[2] / "07_machine_learning/src"))
from pathlib import Path
import sys
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from panel import Archive,reference,match
from archive import prepare

PRICE=['abs1','mean5','mean22']
BASE=PRICE+['log_count','quiet']
SPECS={'price':PRICE,'volume':BASE,'document':BASE+['tone'],'headline':BASE+['finbert']}

def inputs(z,issues,delay):
    """Align the news batch with price features after the specified publication delay."""
    d=issues.copy()
    d.index=pd.to_datetime(d.anchor)
    d['issue_date']=pd.to_datetime(d.date)
    features=d[['issue_date','hits','quiet','log_count','tone','finbert']].shift(delay)
    # No substitution for a missing issue. Only observed empty batches receive the neutral code.
    v=features.loc[features.hits.notna()].copy()
    v.loc[v.quiet.eq(1),['tone','finbert']]=0.
    assert v.notna().all().all() and (v.issue_date<v.index).all()
    return z.join(v,how='inner').sort_index()

def predict(train,test,method,cols):
    """Fit the selected model on training observations and predict the evaluation rows."""
    scale=StandardScaler().fit(train[cols])
    X=scale.transform(train[cols])
    Z=scale.transform(test[cols])
    if method=='ridge':model=Ridge(alpha=1.,fit_intercept=True)
    else:model=RandomForestRegressor(n_estimators=300,min_samples_leaf=10,random_state=2026,n_jobs=1)
    return np.maximum(0,model.fit(X,train.y.to_numpy()).predict(Z))

def forecasts(db,z,ref,issues,delay,method):
    """Generate paired predictions for each model and publication delay."""
    v=inputs(z,issues,delay)
    chosen=ref.loc[ref.index.isin(v.index)]
    paths=[];log=[]
    for period,a in chosen.groupby(chosen.index.to_period('M')):
        fit=pd.offsets.BDay().rollforward(period.start_time)
        t,release=db.training(v,fit)
        u=v.loc[a.index]
        nnews=int(t.hits.gt(0).sum())
        assert t.end.max()<=release<fit<=u.index.min() and nnews>=100 and len(t)>=252
        assert (u.vintage<u.index).all() and (u.issue_date<u.index).all()
        threshold=t.loc[t.hits.gt(0),'tone'].quantile(.1)
        ts=dict(method=method,delay=delay,month=str(period),refit=fit,release=release,latest_label=t.end.max(),
                train_n=len(t),train_positive=nnews,eval_n=len(a),lower_tenth=threshold)
        log.append(ts)
        block=u[['end','issue_date','vintage','last','hits','quiet','log_count']].copy()
        block['negative_tail']=u.hits.gt(0)&(u.tone<=threshold)
        block['method']=method;block['delay']=delay;block['refit']=fit
        for key,cols in SPECS.items():block[key]=predict(t,u,method,cols)
        block['target']=a.target
        assert block.notna().all().all()
        paths.append(block)
        print(method,delay,period,len(t),nnews,len(a),flush=True)
    f=pd.concat(paths).rename_axis('date').reset_index()
    assert f.date.is_unique and len(log)==36
    return f,pd.DataFrame(log)

def bootstrap(d,L):
    """Estimate sampling uncertainty by drawing consecutive blocks of paired observations."""
    n=len(d)
    s=np.random.default_rng(2026).integers(n,size=(5000,(n+L-1)//L))
    take=((s[:,:,None]+np.arange(L))%n).reshape(5000,-1)[:,:n]
    draws=d[take].mean(axis=1)
    low,high=np.quantile(draws,[.025,.975])
    p=(1+np.sum(draws-d.mean()>=d.mean()))/5001
    return low,high,p

def evaluate(f,out):
    """Compare the fitted forecasts on identical eligible dates."""
    scores=[];tests=[]
    common=set(f.loc[f.delay.eq(0),'date']) & set(f.loc[f.delay.eq(1),'date'])
    for (method,delay),g in f.groupby(['method','delay']):
        g=g.sort_values('date')
        a=g.end
        case=a.dt.year==2026
        windows={'2024':a.dt.year==2024,'2025':a.dt.year==2025,'2026':case,
            'validation':a.dt.year<2026,'without_March':case&(a.dt.month!=3),
            'matched_delay':case&g.date.isin(common),'covered_2026':case&g.hits.gt(0)}
        for label,mask in windows.items():
            u=g.loc[mask]
            stats=dict(method=method,delay=delay,period=label,n=len(u),positive=(u.hits>0).sum())
            assert len(u)>=60
            losses={}
            for m in SPECS:
                diff=(u[m]-u.target).to_numpy()
                losses[m]=abs(diff)
                stats[m+'_mae']=abs(diff).mean()
                stats[m+'_rmse']=np.sqrt(np.mean(diff**2))
            for base,ext in [('price','volume'),('volume','document'),('volume','headline')]:
                gain=losses[base]-losses[ext]
                stats[ext+'_gain_pct']=100*gain.mean()/losses[base].mean()
                for L in [5,10]:
                    lo,hi,p=bootstrap(gain,L)
                    tests.append(dict(method=method,delay=delay,period=label,n=len(u),base=base,added=ext,
                        block=L,gain=gain.mean(),gain_pct=stats[ext+'_gain_pct'],low=lo,high=hi,p_one_sided=p))
            scores.append(stats)
    for key,rows in [('scores',scores),('bootstrap',tests)]:
        pd.DataFrame(rows).to_csv(out/(key+'.csv'),index=False,float_format='%.12g')

def run(out):
    """Execute the experiment and write its results to the requested directory."""
    out=Path(out);out.mkdir(exist_ok=False,parents=True)
    issues=prepare(out)
    db=Archive();z=db.build();a=reference();match(db,z,a)
    assert not issues.strict_ok.any()
    records=[];logs=[]
    for delay,method in [(0,'ridge'),(1,'ridge'),(0,'forest')]:
        f,log=forecasts(db,z,a,issues,delay,method)
        records.append(f);logs.append(log)
    allf=pd.concat(records)
    allf.to_csv(out/'predictions.csv',index=False,float_format='%.12g')
    pd.concat(logs).to_csv(out/'training.csv',index=False,float_format='%.12g')
    evaluate(allf,out)
if __name__=='__main__':run(sys.argv[1])
