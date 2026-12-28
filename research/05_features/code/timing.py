from core import *
def editions(dates):
    """Map dates to earlier archived price releases."""
    raw=get('editions',None)
    raw['date']=pd.to_datetime(raw.date)
    raw['vintage']=pd.to_datetime(raw.vintage)
    v=get('editions_index','vintage')
    last=get('markets')
    last=last[last.name.eq('Brent')].value
    assert (raw.date<=raw.vintage).all() and not raw.duplicated(['date','vintage']).any()
    items=[]
    for stamp,z in raw.groupby('vintage'):
        p=z.set_index('date').value.sort_index()
        assert p.index.max()==pd.Timestamp(v.loc[stamp,'last_observation'])
        p=p.reindex(pd.bdate_range(p.index.min(),p.index.max()))
        a=(100*(p/p.shift()-1)).abs()
        items.append([stamp,p.index.max(),p.iloc[-1],a.iloc[-1],a.rolling(5).mean().iloc[-1],a.rolling(22).mean().iloc[-1]])
    cols=['vintage','last_day','last_price','released_abs1','released_abs5','released_abs22']
    x=pd.DataFrame(items,columns=cols)
    x=v[['state']].reset_index().merge(x,how='left',on='vintage',validate='1:1')
    t=prior(dates,x,'vintage')
    t['age']=(t.index-t.last_day).dt.days
    # Compare the first catalogued appearance after a confirmed earlier snapshot.
    r=raw.sort_values(['date','vintage']).groupby('date').agg(first_seen=('vintage','min'),versions=('value','nunique'),initial=('value','first'),latest=('value','last'))
    r=r[r.index>v.index.min()].copy()
    r['delay_days']=(r.first_seen-r.index).dt.days
    r['final_extract']=last.reindex(r.index)
    r['different']=r.initial.ne(r.final_extract)&r.final_extract.notna()
    return t,r
def news():
    """Assemble the available news records and summarise their coverage."""
    b=pd.concat([get(m+'_batches',None) for m in ['old','extra']],ignore_index=True)
    n=pd.concat([get(m+'_titles',None) for m in ['old','extra']],ignore_index=True)
    b['stamp']=pd.to_datetime(b.batch.astype(str),format='%Y%m%d%H%M%S',utc=True)
    assert b.stamp.is_unique and b.stamp.dt.strftime('%Y-%m-%d').eq(b.date).all()
    assert (b.stamp.dt.minute%15==0).all() and (b.stamp.dt.second==0).all()
    assert b.groupby('date').size().eq(96).all()
    assert n.record.is_unique and set(n.record.str.split('-').str[0])<=set(b.batch.astype(str))
    assert pd.to_datetime(n.batch_utc,utc=True).dt.strftime('%Y-%m-%d').eq(n.date).all()
    for k in ['title_key','url_hash']:assert not n.duplicated(['date',k]).any()
    assert np.allclose(n.positive+n.negative+n.neutral,1) and np.allclose(n.signed,n.positive-n.negative)
    n['negative_hit']=n[['positive','negative','neutral']].idxmax(axis=1).eq('negative')
    n['bad_tag']=n.tag_check.ne('ordered')
    n['diff']=(n.signed-n.archived_signed).abs()
    base=b.groupby('date').agg(files=('batch','size'),records=('records','sum'),readable=('titles','sum'))
    scores=n.groupby('date').agg(hits=('record','size'),outlets=('source','nunique'),tone=('document_tone','mean'),finbert=('signed','mean'),dispersion=('signed','std'),negatives=('negative_hit','sum'),bad_tags=('bad_tag','sum'),mean_rescore_delta=('diff','mean'))
    z=base.join(scores)
    z.index=pd.to_datetime(z.index)
    assert z.hits.gt(0).all() and get('inventory').reindex(z.index).listed.eq(96).all()
    z['log_count']=np.log1p(z.hits)
    z['quiet']=z.hits.eq(0).astype(int)
    z['hits_10k']=1e4*z.hits/z.readable
    z['negative_10k']=1e4*z.negatives/z.readable
    z['negative_share']=z.negatives/z.hits
    # Calendar reindexing prevents a sparse day from becoming yesterday's news.
    u=z.asfreq('D')
    z['tone_diff']=u.tone.diff()
    z['finbert_diff']=u.finbert.diff()
    z['finbert_momentum3']=u.finbert-u.finbert.shift().rolling(3).mean()
    z['volume_surprise3']=u.log_count-u.log_count.shift().rolling(3).mean()
    z['intensity_gap3']=u.hits_10k-u.hits_10k.shift().rolling(3).mean()
    z['strict_ok']=False
    return z
def select_known(rows,cutoff):
    """Exclude missing, simultaneous and late releases even if another timestamp passes."""
    required=['published','arrived','scored']
    times=rows[required].apply(lambda s:pd.to_datetime(s,utc=True,errors='coerce'))
    return times.notna().all(axis=1)&times.lt(cutoff).all(axis=1)&times.published.le(times.arrived)&times.arrived.le(times.scored)&times.arrived.ge(cutoff-pd.Timedelta('24h'))
def audit_dates(index,baselines,targets):
    """Check feature dates and outcome dates against the forecast calendar."""
    h=targets[targets.market.eq('Brent')].copy()
    a=baselines[baselines.market.eq('Brent')]
    p=pd.DataFrame(index=index)
    p['fold']=h.fold
    p['target_ok']=h.target_ok
    p['history_ok']=a[['abs1','abs5','abs22']].notna().all(axis=1)
    return p
def boundaries(meta,raw):
    """Check that model inputs and labels respect the evaluation boundaries."""
    # Only show potential training histories. A missing release blocks the corresponding fit.
    r=raw[raw.name.eq('Brent')].sort_index()
    assert r.reference_utc.isna().all() and r.available_at_utc.isna().all()
    rows=[]
    for month in pd.period_range('2024-01','2026-12',freq='M'):
        origin=meta.index[meta.index.to_period('M')==month].min()
        train=meta[(meta.index<origin)&(meta.end<origin)&meta.target_ok&meta.history_ok]
        rows.append([str(month),origin,train.end.max(),len(train),int(train.has_day.sum()),0,0,False,'unknown local cut-off, release and score-ready times'])
    return pd.DataFrame(rows,columns=['month','first_anchor','latest_prior_end','calendar_pairs','with_proxy_news','strict_pairs','strict_news','fit_allowed','reason'])
