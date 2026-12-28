"""Offline audits of the frozen research extracts. No raw index levels are required."""
from pathlib import Path
import pandas as pd
import numpy as np
import hashlib
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'data'
O=ROOT/'audit'
O.mkdir(exist_ok=True)
def write(x,n):
    """Save a named source audit table."""
    x.to_csv(O/(n+'.csv'),index=False,date_format='%Y-%m-%d')
def read(n):
    """Read the requested input table with its recorded column names."""
    return pd.read_csv(D/(n+'.csv'),parse_dates=['date'])
if (ROOT/'checksums.txt').exists():
    for line in (ROOT/'checksums.txt').read_text().splitlines():
        digest,file=line.split('  ')
        if hashlib.sha256((ROOT/file).read_bytes()).hexdigest()!=digest:raise ValueError('Changed input '+file)
# Resolve inconsistent dates first, then quarantine every competing value on a disputed day.
ke=read('CBK_evidence')
ke['issue']=pd.to_datetime(ke.issue)
ke['reason']=''
lag=(ke.issue-ke.date).dt.days
ke.loc[(ke.date.dt.weekday>=5)|~lag.between(0,18),'reason']='outside issue window or weekend'
v=ke[ke.reason==''].groupby(['date','series']).value.transform('nunique')
ke.loc[v[v>1].index,'reason']='conflicting bulletin values'
ke.loc[(ke.date==pd.Timestamp('2026-08-14'))&(ke.series=='NASI'),'reason']='unconfirmed outlier between neighbouring sessions'
write(ke[ke.reason!=''],'CBK_exceptions')
clean=ke[ke.reason==''].sort_values(['date','issue']).drop_duplicates(['date','series'])
wide=clean.pivot(index='date',columns='series',values='value')
write(wide.reset_index(),'Kenya')
assert np.allclose(wide.loc['2026-11-12',['NASI','USDKES']],[241.56,129.96])
assert (ke[ke.reason=='conflicting bulletin values'].date.nunique()==6)
# Align by observation date only for a coverage check, never for forecasting.
s={k:wide[k].dropna() for k in ['USDKES','NASI']}
for key,col in [('DCOILBRENTEU','DCOILBRENTEU'),('DTWEXBGS','DTWEXBGS'),('DGS10','DGS10'),('DFF','DFF'),('GPR','GPRD'),('SF_tone','News Sentiment'),('energy-security','tone'),('israel-iran','tone'),('Forexite','xauusd')]:
    t=read(key).set_index('date')
    assert t.index.is_unique and t.index.is_monotonic_increasing
    s[key]=t[col].dropna()
    assert np.isfinite(s[key]).all()
for key in ['SP500_dates','XNYS','H10_dates','events']:
    t=read(key)
    assert t.date.is_unique
    s[key]=pd.Series(1,index=t.date)
for key in ['DCOILBRENTEU','USDKES','NASI','DTWEXBGS','Forexite']:
    assert (s[key]>0).all()
# Do not silently splice providers or resolve a conflict using the latest vintage.
fx=read('CBK_long').set_index('date').rate
comp=wide[['USDKES']].dropna().join(fx.rename('long'))
comp['gap']=comp.long-comp.USDKES
write(comp.reset_index(),'FX_comparison')
exclude=fx.index[(fx.index.dayofweek>=5)|fx.index.isin(comp.index[comp.gap.abs()>.005001])]
write(fx.loc[exclude].rename('unverified').reset_index(),'FX_exceptions')
write(fx.drop(exclude).rename('usd_kes').reset_index(),'FX_screened')
s['CBK_long']=fx
s['Gold_check']=read('Gold_check').set_index('date').rate
assert all(t.index.is_unique and (t>0).all() for t in [fx,s['Gold_check']])
cross=s['Forexite'].to_frame('forexite').join(s['Gold_check'].rename('blended'))
cross['absolute_gap']=(cross.forexite-cross.blended).abs()
write(cross.reset_index(),'Gold_comparison')
dates=pd.date_range('2026-01-01','2026-12-23')
grid=pd.DataFrame({k:dates.isin(q.index).astype(int) for k,q in s.items()},index=dates)
six=['DCOILBRENTEU','SP500_dates','NASI','USDKES','DGS10','Forexite']
grid['six_present']=grid[six].min(axis=1)
grid['strict_ready']=0
grid['day']=dates.day_name()
write(grid.rename_axis('date').reset_index(),'coverage_2026')
write(grid.drop(columns='day').groupby(dates.strftime('%Y-%m')).sum().rename_axis('month').reset_index(),'monthly')
idx=s['SP500_dates'].index
cal=s['XNYS'].loc[idx.min():idx.max()].index
write(pd.DataFrame({'date':idx.symmetric_difference(cal)}),'calendar_differences')
h=read('H10_issues')
h['issue']=pd.to_datetime(h.issue)
assert (h.issue>h.date).all() and h.issue.isin(s['H10_dates'].index).all()
h['latest']=h.date.map(s['DTWEXBGS'])
h['differs']=~np.isclose(h.as_published,h.latest,rtol=0,atol=.00001)
h['days_to_issue']=(h.issue-h.date).dt.days
assert len(h[h.date==pd.Timestamp('2026-08-03')])==2
write(h,'release_comparison')
g=read('GKG_index')
b=pd.read_csv(D/'GKG_batches.csv',dtype={'batch_utc':str})
c=pd.read_csv(D/'GKG_candidates.csv',dtype={'batch_utc':str,'tag_utc':str})
assert g.date.is_unique and b.batch_utc.is_unique and c.record.is_unique
assert (b.candidate_hits==b.batch_utc.map(c.batch_utc.value_counts()).fillna(0)).all()
assert c.tone.between(-100,100).all()
c['tag']=pd.to_datetime(c.tag_utc,format='%Y%m%d%H%M%S',errors='coerce')
c['tag_after_batch']=c.tag>pd.to_datetime(c.batch_utc,format='%Y%m%d%H%M%S')
c['date']=c.batch_utc.str[:8]
b['date']=b.batch_utc.str[:8]
u=b.groupby('date').agg(batches=('batch_utc','size'),records=('rows','sum'),tone_parsed=('tone_rows','sum'),provider_tags=('precise_tag','sum'),hits=('candidate_hits','sum'))
u=u.join(c.groupby('date').agg(distinct_urls=('url','nunique'),candidate_tags=('tag','count'),late_tags=('tag_after_batch','sum'))).fillna(0).astype(int)
assert u.at['20260302','batches']==96
write(u.reset_index(),'news_screen')
rows=[]
def item(key,t,units='observations'):
    """Record coverage and units for one item in the source inventory."""
    d=pd.DatetimeIndex(t)
    rows.append([key,d.min(),d.max(),len(d),int((d.year==2026).sum()),units])
for k,v in s.items():item(k,v.index,'dates' if k in ['SP500_dates','XNYS','H10_dates','events'] else 'values')
item('CBK_evidence',ke.date,'source rows')
item('H10_issues',h.issue,'release rows')
item('GKG_index',g.date,'days indexed')
for k,a in [('GKG_batches',b),('GKG_candidates',c)]:item(k,pd.to_datetime(a.date,format='%Y%m%d'),'batches' if k.endswith('batches') else 'candidates')
stats=pd.DataFrame(rows,columns=['series','first','last','count','in_2026','unit'])
reg=pd.read_csv(ROOT/'catalogue.csv')
assert set(reg.series)==set(stats.series) and reg.series.is_unique
write(reg.merge(stats,on='series',validate='one_to_one'),'register')
print(stats.to_string(index=False))
print('Coincident days',grid.six_present.sum(),'calendar differences',len(idx.symmetric_difference(cal)))
print('Rows with differing vintages',h.differs.sum(),'on 2026 observation dates',h[h.date.dt.year==2026].differs.sum())
print('GKG',g.listed.sum(),'complete 2026 days',len(g[(g.date.dt.year==2026)&(g.listed==96)]))
print(u.loc['20260302'].to_dict(),ke.reason.value_counts().to_dict())
