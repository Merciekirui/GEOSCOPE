"""Independent forward-pair reconstruction and family-level stress tests."""
from prices import read,ridge,vintage
from metrics import holm
from markets import load
import pandas as pd,numpy as np
names=['SP500','NASI','USDKES','US10Y','Gold']
def resample(v,tail,other,block):
    """Estimate overall and conditional savings by jointly resampling blocks of errors."""
    rng=np.random.default_rng(2026)
    n=len(v);draws=[]
    counts=np.column_stack([v,v*tail,tail,v*other,other])
    for _ in range(25):
        idx=(rng.integers(n,size=(200,(n+block-1)//block,1))+np.arange(block))%n
        sums=counts[idx.reshape(200,-1)[:,:n]].sum(1)
        with np.errstate(invalid='ignore'):
            draws.append(np.c_[sums[:,0]/n,sums[:,1]/sums[:,2]-sums[:,3]/sums[:,4]])
    boot=np.vstack(draws)
    for col,est in enumerate([v.mean(),v[tail].mean()-v[other].mean()]):
        sample=boot[:,col];sample=sample[np.isfinite(sample)]
        lo,hi=np.quantile(sample,[.025,.975])
        p=(1+np.sum(sample>=2*est))/(len(sample)+1)
        yield est,lo,hi,p
def portion(frame):
    """Return the percentage of baseline absolute error saved by the extended forecast."""
    return 100*(1-abs(frame.y-frame.extra).mean()/abs(frame.y-frame.base).mean())
def paired(k,data,base,lag):
    """Align earlier market histories at the chosen delay and refit both daily forecasts."""
    r=data[k]['abs'].dropna()
    prices=pd.DataFrame(dict(last=r,five=r.rolling(5).mean(),month=r.rolling(22).mean(),observed=r.index))
    # Guard the feature clock before joining any targets. Never forward-fill a price.
    f=pd.merge_asof(base.reset_index(),prices.reset_index(drop=True),left_on='asof',right_on='observed',allow_exact_matches=False)
    f=f.set_index('anchor')
    target=data[k].rename_axis('end').reset_index().dropna().set_index('start')
    f['y']=target['abs'];f['end']=target.end
    f=f.dropna()
    f=f[(f.index.year<2023)|(f.index.year==f.end.dt.year)]
    assert (f.observed<f['asof']).all() and (f.index<f.end).all()
    out=[]
    for month,z in f[f.index.year>=2024].groupby(lambda d:d.to_period('M')):
        fit=pd.offsets.BDay().rollforward(month.start_time)
        t=f[f.end<fit-pd.Timedelta(days=7)]
        covered=t.loc[t.quiet==0,'tone']
        if len(t)<252 or len(covered)<100:continue
        z=z.copy()
        cols=['last','five','month','ln','quiet','tone','usd']
        z['base']=ridge(t,z,cols)
        z['extra']=ridge(t,z,cols+['oil'])
        z['low']=(z.quiet==0)&(z.tone<=covered.quantile(.1))
        out.append(z)
    return pd.concat(out)
def cross(out,sp):
    """Refit the cross-market comparisons at each delay and adjust the resulting tests."""
    x,_,_=vintage()
    data=load(sp)
    news=read('nlp8_issues',parse_dates=['anchor','date']).set_index('anchor')
    d=read('dollar',parse_dates=['vintage','observed'])
    old=read('p9_paired',parse_dates=['anchor']).query("way=='forward'")
    allrows=read('p10_predictions',parse_dates=['anchor'])
    sch=read('p10_schedule',parse_dates=['anchor','end','fit','edition','oil_date'])
    chk=read('p9_timing',parse_dates=['anchor','end','fit']).query("way=='forward'")
    key=['market','anchor','end','fit']
    assert (sch.edition<sch.anchor).all() and (sch.oil_date<=sch.edition).all()
    assert len(chk.merge(sch,on=key,validate='one_to_one'))==len(chk)==(sch.market!='Brent').sum()
    for c,b in [('base','base'),('gain','gain'),('pred_add','additive'),('tail','low')]:
        z=old.merge(allrows,on=['market','anchor'],validate='one_to_one',suffixes=('_a','_b'))
        assert len(z)==len(old) and np.allclose(z[c+'_a' if c==b else c],z[b+'_b' if c==b else b])
    main=read('p10_inference').query("year==2026 & model=='increment'").copy()
    news=news[news.status=='ok'].copy()
    news.loc[news.quiet==1,'tone']=0
    news['ln']=np.log1p(news.hits)
    res=[];delays=[]
    price=pd.read_csv(out/'news_replay.csv',parse_dates=['date']).query('lag==0 & date>="2026-01-01"').set_index('date')
    def test(k,v,t,o):
        """Evaluate the paired saving under both block lengths."""
        for L in [5,10]:
            for j,(est,lo,hi,p) in enumerate(resample(v,t,o,L)):
                if k=='Brent' and j:continue
                h='H1' if k=='Brent' else 'H3' if j else 'H2'
                enough=min(t.sum(),o.sum())>=20 if j else len(v)>=60
                a=main[(main.market==k)&(main.block==L)&(main.test==('contrast' if j else 'mean'))].iloc[0]
                assert len(v)==a.n and bool(enough)==a.enough and np.isclose(a.estimate,est,atol=1e-9)
                if enough:assert np.allclose([lo,hi,p],[a.lo,a.hi,a.p],atol=1e-8),(k,p,a.p)
                res.append([k,h,L,len(v),t.sum(),o.sum(),enough,est,lo if enough else None,hi if enough else None,p if enough else None,'refit'])
    h=sch.query("market=='Brent' and anchor>='2026-01-01'").set_index('anchor').loc[price.index]
    test('Brent',(abs(price.target-price.base)-abs(price.target-price.tone_model)).to_numpy(),h.low.to_numpy(bool),((h.low==0)&(h.quiet==0)).to_numpy())
    for lag in [0,2,5]:
        f=news[['ln','quiet','tone']].copy()
        f['asof']=f.index-pd.offsets.BDay(lag)
        f['oil']=f.index.map(x.abs1)
        u=pd.merge_asof(f.reset_index(),d,left_on='anchor',right_on='vintage',allow_exact_matches=False)
        assert (u.observed<=u.vintage).all() and (u.vintage<u.anchor).all()
        f['usd']=u.abs_move_pct.to_numpy()
        for k in names:
            if k not in data:continue
            z=paired(k,data,f,lag)
            ref=sch[sch.market==k].set_index('anchor')
            if lag==0:
                assert z.index.equals(ref.index) and np.array_equal(z.low,ref.low)
                if k!='SP500':
                    v=old[old.market==k].set_index('anchor').loc[z.index]
                    assert np.allclose(z.base,v.base) and np.allclose(z.extra,v.pred_add)
            q=z[z.end.dt.year==2026]
            assert q.index.equals(ref[ref.index.year==2026].index)
            delays.append([k,lag,len(q),portion(q),portion(q[q.end.dt.month!=3]),q.observed.rsub(q.index.to_series()).dt.days.median()])
            if lag==0:
                test(k,(abs(q.y-q.base)-abs(q.y-q.extra)).to_numpy(),q.low.to_numpy(bool),((~q.low)&(q.quiet==0)).to_numpy())
    if not sp:
        for a in main[main.market=='SP500'].itertuples():
            res.append(['SP500','H3' if a.test=='contrast' else 'H2',a.block,a.n,a.tail,a.other,a.enough,a.estimate,a.lo,a.hi,a.p,'stored aggregate'])
    r=pd.DataFrame(res,columns='market hypothesis block n low other enough gain lo hi p source'.split())
    for col,by in [('protocol',['block','hypothesis']),('joint',['block'])]:
        for _,g in r.groupby(by):
            r.loc[g.index,col]=holm(g.p.fillna(1))
        r.loc[~r.enough,col]=np.nan
    r.to_csv(out/'primary.csv',index=False)
    pd.DataFrame(delays,columns='market extra_weekdays n gain_pct omit_march_pct median_age_days'.split()).to_csv(out/'destination_delays.csv',index=False)
    sec=read('p10_inference').query("year==2026 & model!='increment' & test=='mean'").copy()
    sec['across_18']=sec.groupby('block').p.transform(holm)
    sec.to_csv(out/'secondary.csv',index=False)
    print('All primary checks passed.')
