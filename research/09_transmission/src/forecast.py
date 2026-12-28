"""Expanding paired forecasts. Timing is approximate where verified release instants are absent."""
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
def project(data,out):
    """Refit destination forecasts with and without the latest available oil move."""
    news=pd.read_csv('input/issues.csv',parse_dates=['anchor','date']).set_index('anchor')
    assert news.index.is_unique and not news.strict_ok.any() and (news.index-news.date).dt.days.eq(1).all()
    a=Archive()
    common,oil=signals(news,a)
    common['oil_edition']=oil.edition
    idx=common.index
    rows=[];fits=[];reject=[]
    for k in MARKETS:
        if k not in data:continue
        h=history(data[k]['abs'])
        dest=h.reindex(idx-pd.Timedelta(days=1),method='ffill').set_axis(idx)
        for way in ['forward','reverse']:
            own,extra,target=(dest,oil,k) if way=='forward' else (oil,dest,'Brent')
            x=common.join(own[['latest','five','month','observed']])
            for tag,col in [('add','latest'),('older1','lag1'),('older5','lag5'),('date0','observed'),('date1','d1'),('date5','d5')]:
                x[tag]=extra[col]
            labels=data[target].rename_axis('date').reset_index().dropna().set_index('start')
            x['y']=labels['abs']
            x['end']=labels['date']
            year=x.end.dt.year
            why=np.select([news.status.ne('ok'),x.end>data[k].index.max(),x.y.isna(),(idx.year!=year)&(idx.year>=2023),x.isna().any(axis=1)],
                          ['issue gap','outside source coverage','no adjacent target','boundary','missing history'],default='eligible')
            reject.append(pd.DataFrame({'anchor':idx,'market':k,'way':way,'status':why}))
            x=x[why=='eligible'].copy()
            assert (x.index<x.end).all() and all((x[z]<x.index).all() for z in ['observed','date0','date1','date5','usd_date'])
            for month in pd.date_range('2024-01-01','2026-12-01',freq='MS'):
                ref=pd.offsets.BDay().rollforward(month)
                te=x[x.index.to_period('M')==month.to_period('M')].copy()
                if not len(te):continue
                if way=='reverse':
                    v=a.prior(ref)
                    tr=x[x.end<ref].copy()
                    tr['y']=tr.end.map(a.snapshot(v)[1].abs())
                    tr=tr.dropna()
                else:
                    tr=x[x.end<ref-pd.Timedelta(days=7)].copy()
                covered=tr.loc[tr.quiet==0,'tone']
                threshold=covered.quantile(.1)
                ok=len(tr)>=252 and len(covered)>=100
                fits.append([k,way,ref,len(tr),len(covered),tr.end.max(),len(te),threshold,ok])
                if not ok:continue
                assert tr.end.max()<ref<=te.index.min()
                te['tail']=(te.quiet==0)&(te.tone<=threshold)
                te['base']=ridge(tr,te,BASE)
                for add in ['add','older1','older5']:
                    te['pred_'+add]=ridge(tr,te,BASE+[add])
                te['market']=k
                te['way']=way
                te['fit']=ref
                for tag in ['date0','date1','date5','observed','usd_date']:
                    te[tag+'_age']=(te.index-te[tag]).dt.days
                rows.append(te.reset_index())
    d=pd.concat(rows,ignore_index=True)
    assert not d.duplicated(['market','way','anchor']).any()
    d['error']=abs(d.y-d.base)
    d['gain']=d.error-abs(d.y-d.pred_add)
    pd.DataFrame(fits,columns='market way ref train covered last_label test threshold accepted'.split()).to_csv(out/'fits.csv',index=False)
    pd.concat(reject).to_csv(out/'eligibility.csv',index=False)
    # Do not export index levels, changes or row-level forecasts involving the index.
    d[d.market!='SP500'].to_csv(out/'paired.csv',index=False)
    d[['market','way','anchor','end','fit','date0_age','date1_age','date5_age','observed_age','usd_date_age']].to_csv(out/'timing.csv',index=False)
    return d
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
def summarise(d,W,out):
    """Report sample sizes and estimates separately for each comparison."""
    biggest=W.loc['2026':,'Brent'].idxmax()
    rows=[];infer=[];err=[]
    for (k,way,year),z in d.groupby(['market','way',d.end.dt.year]):
        assert z.anchor.is_monotonic_increasing
        t=z['tail'].to_numpy();b=(~t)&(z.quiet==0).to_numpy()
        g=z.gain.to_numpy()
        v1=g[t].mean() if t.any() else np.nan
        v2=g[b].mean() if b.any() else np.nan
        for block in [5,10]:
            draws=bootstrap(g,t,b,block)
            for j,(test,est,ok) in enumerate([('H2',g.mean(),len(z)>=60),('H3',v1-v2,min(t.sum(),b.sum())>=20)]):
                valid=draws[:,j];valid=valid[np.isfinite(valid)]
                lo,hi=np.quantile(valid,[.025,.975]) if ok else [np.nan]*2
                p=(1+np.sum(valid-est>=est))/(1+len(valid)) if ok else np.nan
                infer.append([k,way,year,test,block,len(z),t.sum(),b.sum(),v1,v2,est,ok,lo,hi,p,len(valid)])
        for spec,pred,sub in [('main','add',z),('lag1','older1',z),('lag5','older5',z),
            ('omitMarch','add',z[z.end.dt.month!=3]),('omitPeak','add',z[z.end.dt.to_period('W-FRI')!=biggest.to_period('W-FRI')])]:
            if spec.startswith('omit') and year!=2026:continue
            if not len(sub):continue
            m=sub.error.mean();e=abs(sub.y-sub['pred_'+pred])
            gain=sub.error-e
            neg=sub['tail']; rest=(~neg)&(sub.quiet==0)
            rows.append([k,way,year,spec,len(sub),sub.end.min(),sub.end.max(),m,e.mean(),gain.mean(),100*(1-e.mean()/m) if m else None,
                         gain.quantile(.1),gain.median(),gain.quantile(.9),gain[neg].mean(),gain[rest].mean(),neg.sum(),rest.sum(),biggest])
        for label,col in [('base','base'),('extra','pred_add')]:
            e=abs(z.y-z[col])
            for i in e.nlargest(5).index:
                err.append([k,way,year,label,z.loc[i,'end'],e[i] if k!='SP500' else None])
    q=pd.DataFrame(infer,columns='market way year test block n tail other gain_tail gain_other estimate enough lo hi p draws'.split())
    for _,a in q.groupby(['way','year','test','block']):
        p=a.set_index('market').p.reindex(MARKETS).fillna(1)
        q.loc[a.index,'holm']=a.market.map(dict(zip(MARKETS,holm(p)))).where(a.enough)
    q.to_csv(out/'uncertainty.csv',index=False)
    pd.DataFrame(rows,columns='market way year spec n first last baseline extended gain gain_pct p10 median p90 gain_tail gain_other tail other peak_friday'.split()).to_csv(out/'scores.csv',index=False)
    pd.DataFrame(err,columns='market way year model end absolute_error'.split()).to_csv(out/'largest_errors.csv',index=False)
