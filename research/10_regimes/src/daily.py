"""Expanding paired forecasts. Timing is approximate where verified release instants are absent."""
from pathlib import Path as _Path
import sys as _sys
_sys.path.append(str(_Path(__file__).resolve().parents[2] / "09_transmission/src"))
import pandas as pd
import numpy as np
from vintage import Archive
from network import holm
MARKETS=['SP500','NASI','USDKES','US10Y','Gold']
BASE=['latest','five','month','log_count','quiet','tone','usd']
def history(r):
    """Construct the historical observations available to the forecast."""
    a=r.dropna().abs()
    return pd.DataFrame({'latest':a,'five':a.rolling(5).mean(),'month':a.rolling(22).mean(),
        'lag1':a.shift(),'lag5':a.shift(5),'observed':a.index,'d1':a.index.to_series().shift(),'d5':a.index.to_series().shift(5)})
def signals(news,archive):
    """Build lagged predictors from observations available at each forecast origin."""
    idx=news.index
    usd=pd.read_csv('input/dollar.csv',index_col=0,parse_dates=[0,2])
    refs=usd.index.searchsorted(idx)-1
    assert min(refs)>=0
    u=usd.iloc[refs]
    assert (u.index<idx).all() and (u.observed<=u.index).all()
    oil=pd.DataFrame({v:history(archive.snapshot(v)[1]).iloc[-1] for v in {archive.prior(t) for t in idx}}).T
    oil=oil.loc[[archive.prior(t) for t in idx]].rename_axis('edition').reset_index().set_index(idx).infer_objects()
    assert (oil.edition<idx).all() and (oil.observed<=oil.edition).all()
    common=news[['tone','quiet','log_count']].copy()
    common.loc[common.quiet==1,'tone']=0
    common['usd']=u.abs_move_pct.to_numpy()
    common['usd_edition']=u.index
    common['usd_date']=u.observed.to_numpy()
    return common,oil
def ridge(tr,te,cols):
    """Fit a ridge regression using training-sample scaling and predict the holdout rows."""
    x=tr[cols].to_numpy(float)
    m=x.mean(0);s=x.std(0);s[s==0]=1
    x=(x-m)/s
    y=tr.y.to_numpy(float)
    beta=np.linalg.solve(x.T@x+np.eye(x.shape[1]),x.T@(y-y.mean()))
    return np.maximum(0,y.mean()+((te[cols].to_numpy(float)-m)/s)@beta)
def bootstrap(g,t,b,block):
    """Estimate sampling uncertainty by drawing consecutive blocks of paired observations."""
    n=len(g)
    rng=np.random.default_rng(2026)
    counts=[]
    for _ in range(10):
        m=(rng.integers(n,size=(500,(n+block-1)//block,1))+np.arange(block))%n
        ix=m.reshape(500,-1)[:,:n]
        r=g[ix]
        def avg(mask):
            """Calculate the mean for the requested group of forecasts."""
            z=mask[ix]
            return (r*z).sum(1)/z.sum(1).clip(1)
        diff=avg(t)-avg(b)
        diff[(t[ix].sum(1)==0)|(b[ix].sum(1)==0)]=np.nan
        counts.append(np.column_stack([r.mean(1),diff]))
    return np.vstack(counts)
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import QuantileRegressor

def hybrid(tr,te,cols):
    """Add a forest prediction of the ridge residual to the original ridge forecast."""
    # Fit a fixed second stage to the training residuals. Test errors never enter it.
    res=tr.y.to_numpy()-ridge(tr,tr,cols)
    forest=RandomForestRegressor(n_estimators=100,min_samples_leaf=20,random_state=2026,n_jobs=1)
    return np.maximum(0,ridge(tr,te,cols)+forest.fit(tr[cols],res).predict(te[cols]))

def make(data,out):
    """Build the paired daily market forecasts used to study asymmetric responses."""
    news=pd.read_csv('input/issues.csv',parse_dates=['anchor','date']).set_index('anchor')
    assert news.index.is_unique and not news.strict_ok.any() and (news.index-news.date).dt.days.eq(1).all()
    a=Archive()
    c,oil=signals(news,a)
    idx=c.index
    signed={}
    for v in oil.edition.unique():
        r=a.snapshot(v)[1].dropna()
        signed[v]=(r.iloc[-1],100*((1+r.tail(22)/100).prod()-1))
    c['signed']=oil.edition.map({k:t[0] for k,t in signed.items()})
    c['trend']=oil.edition.map({k:t[1] for k,t in signed.items()})
    c['oil_date']=oil.observed
    c['edition']=oil.edition
    assert np.allclose(c.signed.abs(),oil.latest)
    rows=[];fits=[];qr=[]
    for k in ['Brent']+MARKETS:
        if k not in data:continue
        print('Estimating',k,flush=True)
        own=oil if k=='Brent' else history(data[k]['abs']).reindex(idx-pd.Timedelta(days=1),method='ffill').set_axis(idx)
        x=c.join(own[['latest','five','month','observed']])
        x['add']=oil.latest
        labels=data[k].rename_axis('date').reset_index().dropna().set_index('start')
        x['end']=labels.date
        x['y']=labels['abs']
        # Provisional Brent labels can later disappear. Select training rows from the fit edition.
        if k=='Brent':x['end']=idx+pd.offsets.BDay()
        x=x[(news.status=='ok')&~((idx.year!=x.end.dt.year)&(idx.year>=2023))].copy()
        x=x.dropna(subset=[j for j in x if j!='y' or k!='Brent'])
        assert (x.end>x.index).all() and all((x[t]<x.index).all() for t in ['observed','oil_date','edition','usd_date','usd_edition'])
        base=BASE[:5] if k=='Brent' else BASE
        additive=base+(['tone'] if k=='Brent' else ['add'])
        thresh=additive+['low','interaction']
        for m in pd.date_range('2024-01-01','2026-12-01',freq='MS'):
            ref=pd.offsets.BDay().rollforward(m)
            te=x[x.index.to_period('M')==m.to_period('M')].dropna().copy()
            if not len(te):continue
            if k=='Brent':
                tr=x[x.end<ref].copy()
                tr['y']=tr.end.map(a.snapshot(a.prior(ref))[1].abs())
                tr=tr.dropna()
            else:tr=x[x.end<ref-pd.Timedelta(days=7)].copy()
            covered=tr.loc[tr.quiet==0,'tone']
            cut=covered.quantile(.1)
            ok=len(tr)>=252 and len(covered)>=100
            fits.append([k,ref,len(tr),len(covered),tr.end.max(),cut,ok,len(te)])
            if not ok:continue
            assert tr.end.max()<ref<=te.index.min()
            for frame in (tr,te):
                frame['low']=((frame.quiet==0)&(frame.tone<=cut)).astype(int)
                frame['interaction']=frame.low*frame['add']
            te['fit']=ref;te['market']=k
            te['base']=ridge(tr,te,base)
            te['additive']=ridge(tr,te,additive)
            te['threshold']=ridge(tr,te,thresh)
            te['hybrid']=hybrid(tr,te,additive)
            te['hybrid_threshold']=hybrid(tr,te,thresh)
            rows.append(te.reset_index())
    d=pd.concat(rows,ignore_index=True)
    assert not d.duplicated(['market','anchor']).any()
    # These retrospective diagnostics pool previously scored rows. They never generate a forecast.
    for k,g in d.groupby('market'):
        cols=BASE+([] if k=='Brent' else ['add'])+['low','interaction']
        for quantile in [.5,.9]:
            fit=QuantileRegressor(quantile=quantile,alpha=0,solver='highs').fit(g[cols],g.y)
            assert np.all(np.isfinite(fit.coef_))
            slopes=dict(zip(cols,fit.coef_))
            s=slopes['latest' if k=='Brent' else 'add']
            qr.append([k,len(g),int(g.low.sum()),quantile,s,slopes['interaction'],s+slopes['interaction']])
    pd.DataFrame(qr,columns='market n low q ordinary_slope interaction low_slope'.split()).to_csv(out/'quantiles.csv',index=False)
    pd.DataFrame(fits,columns='market ref train covered last_label cutoff accepted n'.split()).to_csv(out/'fits.csv',index=False)
    h=pd.read_csv('input/h1.csv',parse_dates=['date']).query("method=='ridge' & delay==0").set_index('date')
    z=d[d.market=='Brent'].set_index('anchor')
    assert h.index.equals(z.index)
    for old,new in [('volume','base'),('document','additive'),('target','y'),('negative_tail','low')]:
        assert np.allclose(h[old],z[new],atol=1e-8),old
    d['gain']=(d.y-d.base).abs()-(d.y-d.additive).abs()
    d[d.market!='SP500'].to_csv(out/'predictions.csv',index=False)
    d[['anchor','end','market','fit','low','quiet','edition','oil_date']].to_csv(out/'schedule.csv',index=False)
    return d
def reports(d,out):
    """Tabulate errors and differences by market and sentiment group."""
    specs=[('increment','base','additive'),('threshold','additive','threshold'),
           ('hybrid_threshold','hybrid','hybrid_threshold'),('hybrid','additive','hybrid')]
    scores=[];inference=[];groups=[]
    risk=pd.read_csv('input/risk.csv',parse_dates=['date']).set_index('date').GPRD
    cutoff=risk.loc['2015':'2025'].quantile(.9)
    for (k,yr),z in d.groupby(['market',d.end.dt.year]):
        t=z.low.to_numpy(bool);b=(~t)&(z.quiet==0).to_numpy()
        positive=(z.tone>0)&(z.quiet==0)
        gpr=(z.anchor-pd.Timedelta(days=1)).map(risk)
        for name,f in {'tail':t,'other_covered':b,'positive':positive,'negative':(z.tone<0)&(z.quiet==0),
                'quiet':z.quiet==1,'prior_up':z.signed>0,'prior_down':z.signed<0,'trend_up':z.trend>0,'trend_down':z.trend<0,
                'GPR_high':gpr>=cutoff,'GPR_other':gpr<cutoff}.items():
            u=z[f]
            groups.append([k,yr,name,len(u),u.y.mean(),u.gain.mean(),len(u)>=20,cutoff])
        for label,f1,f2 in specs:
            base=abs(z.y-z[f1]);extended=abs(z.y-z[f2])
            gain=(base-extended).to_numpy()
            n=len(z);tail_gain=gain[t].mean() if t.any() else np.nan
            other_gain=gain[b].mean() if b.any() else np.nan
            for omit,keep in [('none',np.ones(n,dtype=bool)),('March',z.end.dt.month!=3),('peak',z.end.dt.to_period('W-FRI')!=pd.Period('2026-03-06','W-FRI'))]:
                if yr!=2026 and omit!='none':continue
                m=base[keep].mean();e=extended[keep].mean()
                scores.append([k,yr,label,omit,keep.sum(),m,e,100*(1-e/m),t[keep].sum(),b[keep].sum(),
                               gain[keep&t].mean()-gain[keep&b].mean() if (keep&t).any() and (keep&b).any() else np.nan])
            for block in [5,10]:
                draws=bootstrap(gain,t,b,block)
                for j,(test,est,ok) in enumerate([('mean',gain.mean(),n>=60),('contrast',tail_gain-other_gain,min(t.sum(),b.sum())>=20)]):
                    if j and label!='increment':continue
                    v=draws[:,j];v=v[np.isfinite(v)]
                    lo,hi=np.quantile(v,[.025,.975]) if ok else [np.nan]*2
                    p=(1+np.sum(v-est>=est))/(len(v)+1) if ok else np.nan
                    inference.append([k,yr,label,test,block,n,t.sum(),b.sum(),tail_gain,other_gain,est,ok,lo,hi,p])
    q=pd.DataFrame(inference,columns='market year model test block n tail other gain_tail gain_other estimate enough lo hi p'.split())
    q['holm']=q.p
    for _,g in q[q.market!='Brent'].groupby(['year','model','test','block']):
        p=g.set_index('market').p.reindex(MARKETS).fillna(1)
        q.loc[g.index,'holm']=g.market.map(dict(zip(MARKETS,holm(p)))).where(g.enough)
    ref=pd.read_csv('input/reference.csv').query("way=='forward'").copy()
    ref.test=ref.test.map({'H2':'mean','H3':'contrast'})
    keys=['market','year','test','block']
    u=q.query("market!='Brent' and model=='increment'").merge(ref,on=keys,suffixes=('','_old'),validate='one_to_one')
    assert len(u)==len(ref[ref.market.isin(d.market.unique())])
    for c in 'n tail other gain_tail gain_other estimate lo hi p holm'.split():
        assert np.allclose(u[c],u[c+'_old'],atol=1e-10,equal_nan=True),c
    q.to_csv(out/'inference.csv',index=False)
    pd.DataFrame(scores,columns='market year model omit n base extended gain_pct contrast_tail_n contrast_other_n contrast'.split()).to_csv(out/'scores.csv',index=False)
    pd.DataFrame(groups,columns='market year condition n mean_move mean_gain enough gpr_cutoff'.split()).to_csv(out/'conditions.csv',index=False)
    print('Language and transmission benchmark reconciliation passed.',flush=True)
