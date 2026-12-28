"""Expanding monthly Brent forecasts. The target series is used only for scoring."""
from pathlib import Path
import sys, json, math
from functools import lru_cache
import numpy as np
import pandas as pd
from scipy.special import ndtr
from scipy.stats import norm
from arch import arch_model
from statsmodels.stats.multitest import multipletests

C = math.sqrt(2/math.pi)
MED = norm.ppf(.75)
FLOOR = 1e-4
SPECS = {'ARCH':('ARCH',0,0),'GARCH':('GARCH',0,1),'GJR':('GARCH',1,1),'EGARCH':('EGARCH',1,1)}
MODELS = ['Median22','Naive','Mean22','HV22','EWMA','HAR',*SPECS]

def load():
    """Read and validate the observations required for the comparison."""
    price=pd.read_csv('input/brent.csv',index_col=0,parse_dates=[0]).value
    ed=pd.read_csv('input/editions.csv',index_col=0,parse_dates=[0,1])
    diff=pd.read_csv('input/changes.csv',parse_dates=[0,1])
    t=pd.read_csv('input/targets.csv',parse_dates=[0,1])
    assert ed.index.is_monotonic_increasing and ed.index.is_unique
    assert price.index.equals(pd.bdate_range(*price.index[[0,-1]]))
    return price,ed,diff,t.loc[(t.date>='2024') & t.target_ok & ~t.purged].copy()

def history(price,ed,diff,d,clock):
    """Construct the historical observations available to the forecast."""
    # Truncate before transforming. A missing quote invalidates both adjacent returns.
    vintage=pd.NaT
    b=price.loc[price.index<d]
    if clock=='archive':
        idx=ed.index.searchsorted(d)-1
        assert idx>=0
        vintage=ed.index[idx]
        b=b.loc[:ed.at[vintage,'last_quote']].copy()
        for row in diff[diff.vintage==vintage].itertuples():
            b.at[row.date]=row.replacement
        assert b.count()==ed.at[vintage,'quotes'] and vintage<d
    r=b.pct_change(fill_method=None).mul(100).dropna()
    assert r.index[-1]<d and len(r)>252
    return r,vintage

def spec(name,r):
    """Construct the requested zero-mean ARCH-family volatility model."""
    vol,o,q=SPECS[name]
    return arch_model(r,mean='Zero',vol=vol,p=1,o=o,q=q,dist='normal',rescale=False)

def project(name,p,v,k):
    """Propagate fitted variance over the release gap to the target date."""
    # v is the next-step variance. Integrate the remaining Gaussian innovations.
    a=p['alpha[1]']; b=p.get('beta[1]',0); g=p.get('gamma[1]',0); w=p['omega']
    if name!='EGARCH':
        for _ in range(k-1):
            v=w+(a+b+.5*g)*v
        return v
    mu=math.log(v)
    log_factor=0.
    for j in range(k-1):
        mu=w+b*mu
        s=b**j
        x,y=s*(a+g),s*(a-g)
        log_factor+=math.log(math.exp(x*x/2)*ndtr(x)+math.exp(y*y/2)*ndtr(y))-s*a*C
    return math.exp(mu+log_factor)

def har_x(r):
    """Assemble short and long averages for the daily HAR regression."""
    a=r.abs()
    return np.column_stack([np.ones(len(a)),a,a.rolling(5).mean(),a.rolling(22).mean()])

def simple(r):
    """Calculate the reference forecasts from the available returns."""
    x=r.to_numpy()
    a=np.abs(x[-22:])
    ew=np.mean(x[:22]**2)
    for val in x[22:]:
        ew=.94*ew+.06*val**2
    return {'Median22':np.median(a),'Naive':a[-1],'Mean22':a.mean(),
            'HV22':C*np.sqrt(np.mean(a*a)),'EWMA':C*np.sqrt(ew)}

def walk(price,ed,diff,t):
    """Refit on expanding histories and generate date-matched out-of-sample forecasts."""
    forecasts=[]; log=[]
    for clock in ['prior','archive']:
        for month,frame in t.groupby(t.date.dt.to_period('M')):
            ref=pd.offsets.BDay().rollforward(month.start_time)
            train,edition=history(price,ed,diff,ref,clock)
            base=dict(clock=clock,fit_date=ref,fit_vintage=edition,fit_end=train.index[-1],fit_n=len(train))
            params={};har={}
            for name in SPECS:
                f=spec(name,train).fit(disp='off',options={'maxiter':1500},show_warning=False)
                if f.convergence_flag:
                    raise RuntimeError((clock,ref,name,f.optimization_result.message))
                params[name]=f.params
                log.append(dict(**base,model=name,horizon=None,n=len(train),status=f.convergence_flag,
                                loglik=f.loglikelihood,parameters=json.dumps(f.params.to_dict())))
            for row in frame.itertuples():
                d,end=row.date,row.end
                r,vintage=history(price,ed,diff,d,clock)
                last=r.index[-1]
                k=int(np.busday_count(last.date(),end.date()))
                assert k>=2 and end==d+pd.offsets.BDay() and ref<=d
                if k not in har:
                    X=har_x(train)[21:-k]
                    y=train.abs().to_numpy()[21+k:]
                    coefs,_,rank,_=np.linalg.lstsq(X,y,rcond=None)
                    assert rank==4
                    har[k]=coefs
                    log.append(dict(**base,model='HAR',horizon=k,n=len(y),status=0,
                                    loglik=None,parameters=json.dumps(coefs.tolist())))
                out=simple(r)
                out['HAR']=max(0.,har_x(r)[-1]@har[k])
                for name,p in params.items():
                    # Refilter the full visible history. Revised observations can disappear.
                    one=spec(name,r).fix(p).forecast(horizon=1,reindex=False).variance.iloc[-1,0]
                    variance=project(name,p,one,k)
                    assert np.isfinite(variance) and variance>0
                    out[name]=C*np.sqrt(variance)
                v={m+'_v':max(FLOOR,(out[m]/(MED if m=='Median22' else C))**2) for m in MODELS}
                full=r.index[-22:].equals(pd.bdate_range(end=d-pd.offsets.BDay(),periods=22))
                forecasts.append(dict(**base,date=d,end=end,fold=row.fold,vintage=vintage,last=last,
                      age=(d-last).days,horizon=k,consecutive=full,**out,**v))
            print(clock,month,len(frame),flush=True)
    fc=pd.DataFrame(forecasts)
    # Merge outcomes after all predictions have been formed.
    fc=fc.merge(t[['date','target']],on='date',validate='many_to_one')
    return fc,pd.DataFrame(log)

def dm(x,L):
    """Test the mean loss difference with a lag-adjusted variance estimate."""
    d=x-x.mean()
    n=len(x)
    lr=d@d/n+2*sum((1-j/(L+1))*(d[j:]@d[:-j])/n for j in range(1,L+1))
    if lr<=0:return (np.nan,np.nan,np.nan)
    se=np.sqrt(lr/n)
    return se,x.mean()/se,2*norm.sf(abs(x.mean()/se))

def scores(fc):
    """Calculate forecast losses and model comparisons on common dates."""
    scores=[];tests=[]
    full=fc[(fc.clock=='prior')&fc.consecutive].date
    for clock,f in fc.groupby('clock'):
        f=f.sort_values('date')
        groups={'validation':f.end<'2026','2024':f.end.dt.year==2024,'2025':f.end.dt.year==2025,
                '2026':f.end.dt.year==2026,'before':f.end.between('2026-01-01','2026-02-27'),
                'disruption':f.end.between('2026-02-28','2026-03-31'),'later':f.end>='2026-04-01',
                'all':f.end.notna(),'full22':f.date.isin(full),'full22_2026':f.date.isin(full)&(f.end.dt.year==2026)}
        for group,mask in groups.items():
            z=f.loc[mask]
            n=len(z)
            assert z.date.is_unique and n>0
            y=z.target.to_numpy()
            losses={}
            for m in MODELS:
                e=z[m].to_numpy()-y
                v=z[m+'_v'].to_numpy()
                q=np.log(v)+y*y/v
                losses[m]=dict(MAE=abs(e),MSE=e*e,QLIKE=q)
                scores.append(dict(clock=clock,period=group,model=m,n=n,MAE=abs(e).mean(),RMSE=np.sqrt(e@e/n),
                                   QLIKE=q.mean(),floor_count=sum(v<=FLOOR),mean_move=y.mean(),
                                   forecast=z[m].mean(),bias=e.mean(),age=z.age.median()))
            if n<60:continue
            for metric,b in losses['Median22'].items():
                for L in [10,5,20]:
                    records=[]
                    for m in MODELS[1:]:
                        diff=losses[m][metric]-b
                        se,stat,p=dm(diff,L)
                        records.append(dict(clock=clock,period=group,n=n,loss=metric,lags=L,model=m,
                               delta=diff.mean(),se=se,DM=stat,p=p))
                    adj=multipletests([a['p'] for a in records],method='holm')[1]
                    for a,ap in zip(records,adj):tests.append(dict(**a,holm=ap))
    s=pd.DataFrame(scores)
    paired=s.pivot(index=['period','model'],columns='clock',values=['MAE','RMSE','QLIKE'])
    delay=paired.xs('archive',axis=1,level=1)-paired.xs('prior',axis=1,level=1)
    return s,pd.DataFrame(tests),delay.reset_index()

def run(out):
    """Execute the experiment and write its results to the requested directory."""
    out=Path(out)
    out.mkdir(exist_ok=False)
    f,fit=walk(*load())
    s,dmtest,delay=scores(f)
    for name,data in zip(['forecasts','fits','scores','dm','delay'],[f,fit,s,dmtest,delay]):
        data.to_csv(out/(name+'.csv'),index=False,float_format='%.12g')
if __name__=='__main__':run(sys.argv[1])
