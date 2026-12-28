"""Paired retrospective losses. Lower is better. No fitting or tuning here."""
import numpy as np
import pandas as pd
from scipy.stats import norm
from pathlib import Path
import sys

REFS=['Median22','ARCH','GARCH','HAR','EWMA']
def holm(p):
    """Adjust a family of probabilities by Holm’s step-down procedure in the original order."""
    p=np.asarray(p)
    rank=np.argsort(p)
    adj=np.empty(len(p))
    adj[rank]=np.minimum(1,np.maximum.accumulate(p[rank]*np.arange(len(p),0,-1)))
    return adj

def dm(d,L):
    """Test the mean loss difference with a lag-adjusted variance estimate."""
    n=len(d)
    e=d-d.mean()
    lr=e@e/n+2*sum((1-j/(L+1))*(e[j:]@e[:-j])/n for j in range(1,L+1))
    assert lr>0
    se=np.sqrt(lr/n)
    z=d.mean()/se
    return se,z,2*norm.sf(abs(z))

def evaluate(out):
    """Compare the fitted forecasts on identical eligible dates."""
    out=Path(out)
    f=pd.read_csv(out/'predictions.csv',parse_dates=['date','end']).set_index('date')
    ml=list(f.loc[:,'OLS':])
    assert len(ml)==13 and f.index.is_monotonic_increasing and f.index.is_unique
    actual=f.target.to_numpy()
    a=f.end
    case=a.dt.year==2026
    windows={'validation':~case,'2024':a.dt.year==2024,'2025':a.dt.year==2025,'2026':case,
       'before':case&(a<'2026-02-28'),'disruption':a.between('2026-02-28','2026-03-31'),
       'later':a>='2026-04-01','without_March':case&(a.dt.month!=3),'complete22':case&f.full22}
    scores=[];tests=[];monthly=[];boot=[]
    for group,mask in windows.items():
        u=f.loc[mask]
        n=len(u)
        y=u.target.values
        loss={}
        for m in REFS+ml:
            pred=u[m].values
            e=pred-y
            var=u[m+'_v'].values if m in REFS else np.maximum(.0001,pred**2*np.pi/2)
            q=np.log(var)+y*y/var
            loss[m]={'MAE':abs(e),'MSE':e**2,'QLIKE':q}
            scores.append(dict(period=group,model=m,n=n,MAE=abs(e).mean(),RMSE=np.sqrt(np.mean(e*e)),
             QLIKE=q.mean(),mean_move=y.mean(),mean_forecast=pred.mean(),floor_count=(var<=.0001).sum(),
             gain_pct=100*(1-abs(e).mean()/loss['Median22']['MAE'].mean())))
        if group not in ('2026','validation','without_March','complete22'):continue
        for base in REFS[:3]:
            for metric,ref in loss[base].items():
                for L in [10,5,20]:
                    rows=[]
                    for m in ml:
                        d=loss[m][metric]-ref
                        se,z,p=dm(d,L)
                        rows.append(dict(period=group,reference=base,model=m,n=n,metric=metric,lags=L,
                                         delta=d.mean(),se=se,DM=z,p=p))
                    for row,ap in zip(rows,holm([v['p'] for v in rows])):
                        tests.append(dict(**row,holm=ap))
        if group=='2026':
            for L in [5,10]:
                starts=np.random.default_rng(2026).integers(n,size=(5000,(n+L-1)//L))
                idx=((starts[:,:,None]+np.arange(L))%n).reshape(5000,-1)[:,:n]
                for m in ml:
                    gain=loss['Median22']['MAE']-loss[m]['MAE']
                    lo,hi=np.quantile(gain[idx].mean(axis=1),[.025,.975])
                    boot.append(dict(model=m,block=L,gain=gain.mean(),low=lo,high=hi))
    for month,u in f.groupby(f.end.dt.to_period('M')):
        monthly.append(dict(month=str(month),n=len(u),actual=u.target.mean(),
                       **{m:(u[m]-u.target).abs().mean() for m in REFS+ml}))
    for name,rows in [('scores',scores),('dm',tests),('monthly_mae',monthly),('bootstrap',boot)]:
        pd.DataFrame(rows).to_csv(out/(name+'.csv'),index=False,float_format='%.12g')
if __name__=='__main__':evaluate(sys.argv[1])
