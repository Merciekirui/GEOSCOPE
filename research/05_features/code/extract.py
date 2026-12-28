"""Extract screened histories from the private cleaning DB plus the EDA hold lists."""
from pathlib import Path
import sqlite3,sys,hashlib
import pandas as pd
path=Path(sys.argv[1]).resolve()
eda=Path(sys.argv[2])
out=Path(sys.argv[3])
out.mkdir(exist_ok=True,parents=True)
assert hashlib.sha256(path.read_bytes()).hexdigest()==(eda/'data/db.sha256').read_text().split()[0]
for r in (eda/'inputs.sha256').read_text().splitlines():
    h,n=r.split('  ',1)
    assert hashlib.sha256((eda/n).read_bytes()).hexdigest()==h
c=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)
assert c.execute('pragma integrity_check').fetchone()[0]=='ok'
assert c.execute('select count(*) from strict_candidates').fetchone()[0]==0
def query(s):
    """Run a read-only query on the cleaned database."""
    return pd.read_sql(s,c)
m=query('select date,market,feed,screened_value as value,reference_utc,available_at_utc,report_utc,audited from market_history order by feed,date')
m=m[~m.feed.isin(['CBK','AXYS'])].copy()
for market in ['NASI','USDKES']:
    h=pd.read_csv(eda/('results/reconcile_'+market+'.csv'))
    m.loc[m.market.eq(market)&m.date.isin(h.loc[h.exclude,'date']),'value']=None
m['name']=m.feed.map({'EIA':'Brent','Treasury':'US10Y','Forexite':'Gold','KenyaStocks':'NASI','Wanjawa':'NASI_history','Frankfurter_CBK':'USDKES','Dollar':'USDbroad'})
assert m.name.notna().all()
z=query("select date,DCOILWTICO as WTI from global_quotes order by date").set_index('date')
fx=query("select date,series,per_usd from fx_comparison where series in ('DEXINUS','DEXUSEU','DEXJPUS','DEXSFUS')").pivot(index='date',columns='series',values='per_usd')
z=z.join(fx.rename(columns={'DEXINUS':'INR','DEXUSEU':'EUR','DEXJPUS':'JPY','DEXSFUS':'ZAR'}),how='outer')
z=z.reindex(pd.bdate_range(z.index.min(),z.index.max()).strftime('%Y-%m-%d')).rename_axis('date')
z=z.reset_index().melt(id_vars=['date'],var_name='name',value_name='value')
z['market']=z.name
z['feed']=z.name.eq('WTI').map({True:'EIA via FRED',False:'H10 normalised'})
z['audited']=0
m=pd.concat([m,z],ignore_index=True).sort_values(['name','date'])
assert not m.duplicated(['name','date']).any()
m.to_csv(out/'markets.csv',index=False)
for name,sql in {
 'risk':'select date,GPRD,GPRD_ACT,GPRD_THREAT from GPR order by date',
 'hormuz':"select date,n_tanker,n_total from shipping where portname='Strait of Hormuz' order by date",
 'weekly':'select date,issue,scheduled_utc,url,WCESTUS1,WCRFPUS2,WCREXUS2 from weekly_supply order by date',
 'dollar':'select * from dollar_asof_day order by day',
 'axys':'select date,reported_at_utc,url,sha256 from axys order by date',
 'inventory':"select date,listed from gdelt_inventory where date between '2025-02-23' and '2025-02-28' or date between '2026-02-20' and '2026-04-03' order by date",
 'events':'select * from events order by date'
}.items():query(sql).to_csv(out/(name+'.csv'),index=False)
