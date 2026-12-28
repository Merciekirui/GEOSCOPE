"""Price-only stress checks. Never use these outcome-based masks for fitting."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from statsmodels.stats.multitest import multipletests
from model import MODELS,load

def run(out):
    """Recompute price-model losses after omitting event periods and extreme returns."""
    out=Path(out)
    p,_,_,t=load()
    f=pd.read_csv(out/'forecasts.csv',parse_dates=['date','end','last'])
    daily=p.pct_change(fill_method=None)
    # Only accept a Friday with five daily returns in the same Monday to Friday week.
    wk=(p/p.shift(5)-1).where((daily.rolling(5).count()==5)&(p.index.weekday==4))
    fri=wk.loc['2026'].abs().idxmax()
    events=[];boot=[];impact=[]
    for clock,u in f.groupby('clock'):
        u=u.sort_values('end')
        a=u[u.end.dt.year==2026]
        windows={'2026':a,'without_March':a[a.end.dt.month!=3],
           'without_max_week':a[~a.end.between(fri-pd.Timedelta(days=4),fri)],'validation':u[u.end.dt.year<2026]}
        for g,z in windows.items():
            errors=abs(z[MODELS].to_numpy()-z.target.to_numpy()[:,None])
            n=len(z)
            gains=errors[:,0,None]-errors[:,1:]
            for j,m in enumerate(MODELS):
                x=errors[:,j]
                worst=z.iloc[x.argmax()]
                events.append(dict(clock=clock,period=g,n=n,model=m,MAE=x.mean(),RMSE=np.sqrt((x*x).mean()),
                    gain=errors[:,0].mean()-x.mean(),worst_end=worst.end,worst_error=x.max(),
                    largest_week_end=fri,week_return=100*wk[fri]))
            for L in [5,10]:
                rng=np.random.default_rng(2026)
                starts=rng.integers(0,n,(5000,(n+L-1)//L))
                ids=((starts[:,:,None]+np.arange(L))%n).reshape(5000,-1)[:,:n]
                samples=np.column_stack([gains[:,j][ids].mean(axis=1) for j in range(9)])
                gains_mean=gains.mean(axis=0)
                ps=(1+((samples-gains_mean)>=gains_mean).sum(axis=0))/5001
                adj=multipletests(ps,method='holm')[1]
                lo,hi=np.quantile(samples,[.025,.975],axis=0)
                for j,m in enumerate(MODELS[1:]):
                    boot.append(dict(clock=clock,period=g,model=m,block=L,n=n,gain=gains_mean[j],
                                     lower=lo[j],upper=hi[j],p_one_sided=ps[j],holm=adj[j]))
        for d,z in a.groupby(a.end.dt.strftime('%Y-%m')):
            impact.append(dict(clock=clock,month=d,n=len(z),actual=z.target.mean(),age=z.age.median(),
                         **{m:(z[m]-z.target).abs().mean() for m in MODELS}))
    for name,data in [('stress',events),('bootstrap',boot),('monthly_mae',impact)]:
        pd.DataFrame(data).to_csv(out/(name+'.csv'),index=False,float_format='%.12g')
if __name__=='__main__':run(sys.argv[1])
