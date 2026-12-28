"""Separate complete days, sampled issues and availability flags before joining any prices."""
from pathlib import Path as _Path
import sys as _sys
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "shared"))
from pathlib import Path
import numpy as np
import pandas as pd
from cues import PATTERNS
YEARS=[str(i) for i in range(2022,2027)]
def get(parts,suffix):
    """Read the named observations from the relevant input or results files."""
    return pd.concat([pd.read_csv('input/'+part+'_'+suffix+'.csv',dtype={'batch':str,'publisher_tag':str}) for part in parts],ignore_index=True)
def audit(b,n):
    """Check the completeness and consistency of the news archive."""
    assert b.batch.is_unique and n.record.is_unique
    assert b.batch.str[:8].eq(b.date.str.replace('-','')).all()
    stamp=n.record.str.split('-').str[0]
    assert set(stamp)<=set(b[b.status=='ok'].batch)
    assert pd.to_datetime(n.batch_utc,utc=True).dt.strftime('%Y%m%d%H%M%S').eq(stamp).all()
    assert stamp.str[:8].eq(n.date.str.replace('-','')).all()
    assert n.published_verified_utc.isna().all() and n.historical_score_ready_utc.isna().all()
    assert np.allclose(n.positive+n.negative+n.neutral,1) and np.allclose(n.positive-n.negative,n.signed)
    for k in ['title_key','url_hash']:assert not n.duplicated(['date',k]).any()
    assert (b[b.status=='ok'].titles>0).all()
def aggregate(n):
    """Combine the screened items into batch-level counts and sentiment measures."""
    n=n.copy()
    probs=n[['positive','negative','neutral']]
    n['neg']=probs.idxmax(axis=1).eq('negative')
    n['bad']=n.tag_check.ne('ordered')
    n['entropy']=-(probs*np.log(probs.clip(lower=1e-12))).sum(axis=1)/np.log(3)
    g=n.groupby('date')
    z=g.agg(hits=('record','size'),outlets=('source','nunique'),tone=('document_tone','mean'),
        finbert=('signed','mean'),dispersion=('signed','std'),negatives=('neg','sum'),
        bad_tags=('bad','sum'),uncertainty=('entropy','mean'))
    z=z.join(g[list(PATTERNS)+['mixed_cue']].sum())
    z['negative_share']=z.negatives/z.hits
    return z
def prepare(out):
    """Assemble the input tables and verify the expected dates."""
    plan=pd.read_csv('config/calendar.csv',dtype={'batch':str})
    assert plan.anchor.tolist()==pd.bdate_range('2022-01-03','2026-12-22').strftime('%Y-%m-%d').tolist()
    assert (pd.to_datetime(plan.anchor)-pd.to_datetime(plan.date)).eq(pd.Timedelta(days=1)).all()
    assert plan.batch.eq(plan.date.str.replace('-','')+'140000').all()
    b,n=get(YEARS,'batches'),get(YEARS,'titles')
    audit(b,n)
    assert set(plan[plan.listed_1400].batch)==set(b.batch)
    fields=['status','records','titles','keywords','sha256']
    z=plan[['anchor','date','batch','listed']].merge(b[['batch']+fields],on='batch',how='left',validate='one_to_one')
    z.status=z.status.fillna('unlisted')
    z=z.join(aggregate(n),on='date')
    ok=z.status.eq('ok')
    empty=ok & z.hits.isna()
    z.loc[empty,['hits','outlets','negatives','bad_tags',*PATTERNS,'mixed_cue']]=0
    z['quiet']=z.hits.eq(0).astype(float).where(ok)
    z['log_count']=np.log1p(z.hits)
    z['volume_surprise']=z.log_count-z.log_count.shift(1).rolling(20,min_periods=15).mean()
    z['tone_momentum']=z.tone-z.tone.shift(1).rolling(5,min_periods=3).mean()
    z['finbert_momentum']=z.finbert-z.finbert.shift(1).rolling(5,min_periods=3).mean()
    z['strict_ok']=False
    assert z.loc[~ok,['hits','tone','quiet']].isna().all().all()
    assert z.loc[empty,['tone','finbert']].isna().all().all()
    # Risk indices are final-vintage context. Never pass this join to the estimator.
    gpr=pd.read_csv('input/risk.csv')
    context=z[['date','anchor','hits','tone','finbert','threat_cue','action_cue','supply_pressure','relief_cue']].merge(gpr,on='date',how='left',validate='one_to_one')
    context.to_csv(out/'context_only.csv',index=False,float_format='%.12g')
    z.to_csv(out/'issues.csv',index=False,float_format='%.12g')
    f,ft=get(['full'],'batches'),get(['full'],'titles')
    audit(f,ft)
    expect={f'202202{d}{h:02}{m:02}00' for d in [22,23,24] for h in range(24) for m in range(0,60,15)}
    assert set(f.batch)==expect and f.status.eq('ok').all()
    full=f.groupby('date').agg(files=('batch','size'),records=('records','sum'),readable=('titles','sum')).join(aggregate(ft)).reset_index()
    full['origin']='language';full['strict_ok']=False
    full.to_csv(out/'february2022.csv',index=False,float_format='%.12g')
    old=pd.read_csv('input/earlier_days.csv')
    app=pd.concat([old,full[list(old)]],ignore_index=True).sort_values('date')
    assert app.date.is_unique and not app.strict_ok.any()
    app.to_csv(out/'complete_days.csv',index=False,float_format='%.12g')
    compare=z.loc[ok,['date','hits','tone','finbert','sha256']].merge(app[app.hits.notna()][['date','hits','tone','finbert']],on='date',suffixes=('_issue','_day'))
    ledger=pd.concat([pd.read_csv('input/prior_issues.csv',dtype={'batch':str}),f[['batch','sha256']]])
    assert set(compare.sha256)<=set(ledger.sha256)
    compare.to_csv(out/'issue_vs_day.csv',index=False,float_format='%.12g')
    for variable in ['date','batch']:
        assert z[variable].is_unique
    docs=pd.concat([n,ft]).drop_duplicates('record')
    print('Scheduled, acquired, non-empty, quiet, missing',len(z),ok.sum(),z.hits.gt(0).sum(),empty.sum(),(~ok).sum())
    print('Fixed sample',int(z.records.sum()),int(z.titles.sum()),len(n),n.tag_check.value_counts().to_dict())
    print('Full new',len(ft),'distinct IDs across new panels',len(docs),'full days combined',app.hits.count(),app.hits.sum())
    print('Issue to day comparison',len(compare),compare.hits_issue.sum(),compare.hits_day.sum(),compare.tone_issue.corr(compare.tone_day))
    print('Annual coverage',z.groupby(z.anchor.str[:4]).hits.agg(['count','sum']).to_dict())
    return z
