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
def news(out):
    """Assemble the available news records and summarise their coverage."""
    from datetime import date
    b,n=get(['full'],'batches'),get(['full'],'titles')
    audit(b,n)
    assert set(b.batch)=={f"202202{d}{h:02}{m:02}00" for d in [21,25] for h in range(24) for m in range(0,60,15)} and b.sha256.nunique()==192 and b.status.eq('ok').all()
    t=b.groupby('date').agg(files=('batch','size'),records=('records','sum'),readable=('titles','sum')).join(aggregate(n))
    t['strict_ok']=False
    t['origin']='transmission'
    old=pd.read_csv('input/complete_days.csv',index_col='date')
    assert not set(old.index)&set(t.index)
    pd.concat([old,t[old.columns]]).sort_index().to_csv(out/'archive.csv')
