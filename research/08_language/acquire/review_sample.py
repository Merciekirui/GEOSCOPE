"""Sample without prices or polarity scores, using disjoint title and URL hashes."""
import hashlib,json
from pathlib import Path
import pandas as pd
def draw():
    """Select a reproducible set of articles for independent review."""
    pool=[]
    for y in range(2022,2027):
        a=pd.read_csv('tmp/'+str(y)+'_headlines.csv')
        a=a[a.lang.eq('en')&a.lang_conf.ge(.9)&~a.repeat].copy()
        a['url_hash']=a.url_key.map(lambda s:hashlib.sha256(s.encode()).hexdigest())
        a['rank']=a.record.map(lambda s:hashlib.sha256(('geoscope-review-2026-'+s).encode()).hexdigest())
        pool.append(a)
    f=pd.concat(pool).sort_values('rank').drop_duplicates('title_key').drop_duplicates('url_hash')
    chosen=[]
    for accept in [True,False]:
        d=f[f.supply_match==accept]
        pre=d[d.date<'2026']
        chosen.extend([pre.head(20).assign(group='Pilot'),pre.iloc[20:35].assign(group='Blind'),d[d.date>='2026'].head(15).assign(group='Blind')])
    sample=pd.concat(chosen).sort_values(['group','title_key'],ascending=[False,True]).copy()
    sample['id']=sample['rank'].str[:10].str.upper()
    assert len(sample)==100 and sample.id.is_unique
    assert sample.groupby(['group','supply_match']).size().tolist()==[30,30,20,20]
    sample[['id','group','record','date','supply_match','title_key','url_hash']].to_csv('input/review_key.csv',index=False)
    dest=Path('tmp/review')
    dest.mkdir(exist_ok=True)
    public=sample[['id','group','title']].copy()
    data=json.dumps(public.to_dict(orient='records'),ensure_ascii=True).replace('<',r'\u003c').replace('>',r'\u003e')
    ui=Path('acquire/reader.html').read_text().replace('/*ITEMS*/[]',data)
    (dest/'Reader.html').write_text(ui)
    for name,part in public.groupby('group'):
        part=part.assign(relevant='',direction='',language='')
        assert not part.title.str.startswith(('=','-','+','@')).any()
        part.to_csv(dest/(name+'.csv'),index=False,encoding='utf-8-sig')
    print(sample.groupby(['group','supply_match']).size())
if __name__=='__main__':draw()
