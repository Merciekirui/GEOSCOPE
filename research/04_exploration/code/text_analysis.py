"""Compare only full UTC file days. Tone is financial wording, not disruption direction."""
from research import pd,np,read,save,O
def news():
    """Assemble the available news records and summarise their coverage."""
    b=pd.concat([read(x+'_batches') for x in ['base','new']],ignore_index=True)
    n=pd.concat([read(x+'_news') for x in ['base','new']],ignore_index=True)
    assert n.record.is_unique and b.batch.is_unique and set(n.record.str.split('-').str[0])<=set(b.batch.astype(str))
    assert b.groupby('date').size().eq(96).all()
    assert (pd.to_datetime(b.batch.astype(str),format='%Y%m%d%H%M%S').dt.strftime('%Y-%m-%d')==b.date).all()
    assert (n.candidate.eq(1)==(n.supply_match.eq(1)&n.lang.eq('en')&n.lang_conf.ge(.9)&n.within_day_repeat.eq(0))).all()
    f=n[n.candidate.eq(1)].copy()
    assert np.allclose(f.positive+f.negative+f.neutral,1) and np.allclose(f.positive-f.negative,f.signed)
    assert not f.duplicated(['date','title_key']).any()
    f['label']=f[['positive','negative','neutral']].idxmax(axis=1)
    f['missing']=f.time_flag.eq('missing or invalid')
    f['late']=f.time_flag.eq('after batch')
    d=b.groupby('date').agg(files=('batch','size'),records=('records','sum'),titles=('titles','sum'))
    v=f.groupby('date').agg(hits=('signed','size'),sources=('source','nunique'),mean=('signed','mean'),median=('signed','median'),
        tone=('document_tone','mean'),missing=('missing','sum'),late=('late','sum'),p10=('signed',lambda s:s.quantile(.1)),p90=('signed',lambda s:s.quantile(.9)))
    d=d.join(v).join(pd.crosstab(f.date,f.label))
    d['per10k']=10000*d.hits/d.titles
    d['doc_title_r']=f.groupby('date')[['signed','document_tone']].corr().xs('signed',level=1).document_tone
    d['gpr']=read('gpr').set_index('date').GPRD
    save('news',d.reset_index())
    print(d[['records','hits','per10k','mean','tone','negative','positive']].round(3))
    print(d.sum(numeric_only=True)[['files','records','hits','missing','late']])
    print('new files alone',b[b.date.isin(read('new_batches').date)&(~b.batch.astype(str).str.endswith('090000')|b.date.str.startswith('2025'))].records.sum())
    print('model classes',f.label.value_counts().to_dict())
if __name__=='__main__':
    O.mkdir(exist_ok=True,parents=True)
    news()
