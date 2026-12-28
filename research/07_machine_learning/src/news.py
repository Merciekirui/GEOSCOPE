"""Five archive days are a coverage check only. Do not admit them to the price experiment."""
from pathlib import Path
import numpy as np
import pandas as pd
import sys

def news(out):
    """Assemble the available news records and summarise their coverage."""
    b=pd.read_csv('input/gkg_batches.csv',dtype={'batch':str})
    n=pd.read_csv('input/gkg_titles.csv')
    old=pd.read_csv('input/news_days.csv')
    days=pd.read_csv('input/days.csv')
    assert days.date.tolist()==list(pd.bdate_range('2023-10-02','2023-10-06').strftime('%Y-%m-%d'))
    assert days.listed.eq(96).all()
    expected={d.replace('-','')+f'{h:02}{m:02}00' for d in days.date for h in range(24) for m in range(0,60,15)}
    assert set(b.batch)==expected and b.batch.is_unique and b.status.eq('ok').all()
    assert b.batch.str[:8].eq(b.date.str.replace('-','')).all()
    assert n.record.is_unique and set(n.record.str.split('-').str[0])<=expected
    assert pd.to_datetime(n.batch_utc,utc=True).dt.strftime('%Y-%m-%d').eq(n.date).all()
    for k in ['url_hash','title_key']:assert not n.duplicated(['date',k]).any()
    assert n.published_verified_utc.isna().all() and n.historical_score_ready_utc.isna().all()
    assert np.allclose(n.positive+n.negative+n.neutral,1) and np.allclose(n.signed,n.positive-n.negative)
    n['neg']=n[['positive','negative','neutral']].idxmax(axis=1).eq('negative')
    n['bad']=n.tag_check.ne('ordered')
    a=b.groupby('date').agg(files=('batch','size'),records=('records','sum'),readable=('titles','sum'))
    z=a.join(n.groupby('date').agg(hits=('record','size'),outlets=('source','nunique'),tone=('document_tone','mean'),
       finbert=('signed','mean'),dispersion=('signed','std'),negatives=('neg','sum'),bad_tags=('bad','sum'))).reset_index()
    assert z.hits.gt(0).all() and z.files.eq(96).all()
    z['origin']='machine learning'
    z['strict_ok']=False
    total=pd.concat([old,z],ignore_index=True).sort_values('date')
    assert total.date.is_unique and not total.strict_ok.any()
    total.to_csv(Path(out)/'coverage.csv',index=False,float_format='%.12g')
    print(z.to_string(index=False))
    print(z.sum(numeric_only=True).to_dict(),n.tag_check.value_counts().to_dict())
    print(total.hits.count(),total.hits.sum(),total[total.date<'2024'].hits.count())
if __name__=='__main__':news(sys.argv[1])
