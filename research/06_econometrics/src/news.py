"""Report the archive independently. A missing title field is not a quiet market."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

def run(out):
    """Execute the experiment and write its results to the requested directory."""
    b=pd.read_csv('input/gkg_batches.csv',dtype={'batch':str})
    a=pd.read_csv('input/gkg_titles.csv')
    old=pd.read_csv('input/old_days.csv')
    e=pd.read_csv('input/eia_archive.csv')
    days=pd.read_csv('input/days.csv')
    from datetime import datetime
    assert len(days)==11 and set(days.year)==set(range(2015,2026))
    expected={d.replace('-','')+f'{h:02}{m:02}00' for d in days.date for h in range(24) for m in range(0,60,15)}
    assert b.batch.is_unique and set(b.batch)==expected and b.status.eq('ok').all()
    assert b.batch.str[:8].eq(b.date.str.replace('-','')).all()
    assert set(a.record.str.split('-').str[0])<=expected and a.record.is_unique
    assert pd.to_datetime(a.batch_utc,utc=True).dt.strftime('%Y-%m-%d').eq(a.date).all()
    assert np.allclose(a.positive+a.negative+a.neutral,1) and np.allclose(a.positive-a.negative,a.signed)
    assert a.published_verified_utc.isna().all() and a.historical_score_ready_utc.isna().all()
    for k in ['title_key','url_hash']:assert not a.duplicated(['date',k]).any()
    a['neg']=a[['positive','negative','neutral']].idxmax(axis=1).eq('negative')
    a['bad']=a.tag_check!='ordered'
    z=b.groupby('date').agg(files=('batch','size'),records=('records','sum'),readable=('titles','sum'))
    m=a.groupby('date').agg(hits=('record','size'),outlets=('source','nunique'),tone=('document_tone','mean'),
        finbert=('signed','mean'),dispersion=('signed','std'),negatives=('neg','sum'),bad_tags=('bad','sum'))
    z=z.join(m).reset_index()
    z.loc[z.readable.gt(0)&z.hits.isna(),'hits']=0
    z['strict_ok']=False
    assert set(z.date).isdisjoint(old.date)
    all_days=pd.concat([z.assign(origin='benchmark'),old[list(z)].assign(origin='feature')]).sort_values('date')
    assert all_days.date.is_unique and all_days.files.eq(96).all()
    all_days.to_csv(Path(out)/'news_days.csv',index=False,float_format='%.12g')
    assert e.id.is_unique and e.url.is_unique
    counts=e.groupby(e.date.str[:4]).agg(articles=('id','size'),oil=('oil','sum'),oil_context=('oil_context','sum'))
    assert counts.articles.tolist()==pd.read_csv('input/eia_sources.csv').rows.tolist()
    counts.to_csv(Path(out)/'agency.csv',index_label='year')
    print(z[['date','records','readable','hits','bad_tags']].to_string(index=False))
    print(z.sum(numeric_only=True).to_dict(),counts.sum().to_dict(),a.tag_check.value_counts().to_dict())
    print(all_days.groupby(all_days.date.str[:4]).hits.agg(['count','sum']))
if __name__=='__main__':run(sys.argv[1])
