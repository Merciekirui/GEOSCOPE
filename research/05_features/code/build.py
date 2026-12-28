"""Offline snapshot build. The destination must be new. No model is fitted."""
from timing import *
import hashlib,sys
def build(dest):
    """Construct the requested outputs from the prepared observations."""
    for r in (ROOT/'inputs.sha256').read_text().splitlines():
        h,p=r.split('  ',1)
        assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h,p
    dest.mkdir(parents=True,exist_ok=False)
    def put(name,df):
        """Store a named table in the current build."""
        assert not np.isinf(df.select_dtypes(include='number')).any().any(),name
        df.to_csv(dest/(name+'.csv'),index=False,float_format='%.12g')
    raw=get('markets')
    frames,f,y=markets(raw)
    cross=pairs(frames)
    dates=cross.index
    ctx=context(dates)
    asof,visibility=editions(dates)
    N=news()
    assert not raw.audited.any()
    meta=audit_dates(dates,f,y)
    meta['end']=y[y.market.eq('Brent')].end
    br=f[f.market.eq('Brent')].drop(columns='market')
    news_on=N.reindex(dates-pd.Timedelta(days=2))
    news_on['utc_day']=news_on.index
    news_on.index=dates
    meta['has_day']=news_on.hits.notna()
    meta['combined_proxy']=meta.target_ok&meta.history_ok&meta.has_day
    meta['vintage_history']=asof[['released_abs1','released_abs5','released_abs22']].notna().all(axis=1)
    meta['vintage_proxy']=meta.target_ok&meta.vintage_history&meta.has_day
    meta['strict_ok']=False
    put('market_features',f.reset_index())
    put('interval_targets',y.reset_index())
    put('market_pairs',cross.reset_index())
    put('supply_risk',ctx.reset_index())
    put('news_days',N.reset_index())
    put('brent_editions',asof.reset_index())
    put('price_visibility',visibility.reset_index())
    put('eligibility',meta.reset_index())
    put('calendar',boundaries(meta,raw))
    put('vif',diagnostics(f,cross))
    # No target, endpoint or future-dependent eligibility fields in this feature matrix.
    inputs=br.add_prefix('oil_').join(cross.add_prefix('pair_')).join(ctx.add_prefix('context_')).join(asof.add_prefix('edition_'))
    inputs=inputs.join(news_on[['utc_day','hits','log_count','quiet','tone','finbert','dispersion','negative_10k','negative_share','hits_10k','tone_diff','finbert_diff','finbert_momentum3','volume_surprise3','intensity_gap3']].add_prefix('news_'))
    assert inputs.columns.is_unique
    put('brent_features',inputs.reset_index())
    z=meta.groupby('fold').agg(anchors=('target_ok','size'),usable_targets=('target_ok','sum'),full_history=('history_ok','sum'),news_days=('has_day','sum'),calendar_overlap=('combined_proxy','sum'),edition_overlap=('vintage_proxy','sum'),strict=('strict_ok','sum'))
    put('counts',z.reset_index())
    # Independent destination histories stay separate. No stitched feeds.
    screen=f[['market','abs1','abs5','abs22']].reset_index()
    stage2=screen.merge(y.reset_index(),on=['market','date'],validate='1:1')
    stage2['prior_oil']=stage2.date.map(br.abs1)
    stage2['usd']=stage2.date.map(ctx.usd_abs_move_pct)
    stage2['news']=stage2.date.map(news_on.tone)
    stage2['history']=stage2[['abs1','abs5','abs22']].notna().all(axis=1)&stage2.target_ok
    stage2['proxy']=stage2.history&stage2[['prior_oil','usd','news']].notna().all(axis=1)
    stage2['strict']=False
    table=stage2.groupby(['market','fold']).agg(targets=('target_ok','sum'),history=('history','sum'),proxy=('proxy','sum'),strict=('strict','sum')).reset_index()
    put('destinations',table)
    put('coverage',pd.DataFrame({'field':inputs.columns,'n':inputs.count(),'missing':inputs.isna().sum(),'first':inputs.apply(pd.Series.first_valid_index),'last':inputs.apply(pd.Series.last_valid_index)}))
    print(z.to_string())
if __name__=='__main__':build(Path(sys.argv[1] if len(sys.argv)>1 else 'results'))
