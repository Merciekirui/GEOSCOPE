"""Optional. Extract the cleaning snapshot without altering it. Keep output private."""
from pathlib import Path
import sqlite3,sys,hashlib
import pandas as pd
db=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2])
out.mkdir(exist_ok=True,parents=True)
c=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)
assert c.execute('pragma integrity_check').fetchone()[0]=='ok'
assert c.execute('select count(*) from strict_candidates').fetchone()[0]==0
queries={
 'market':"select market,feed,date,screened_value,move from market_history where date>='2026-01-01' order by market,feed,date",
 'wti':"select date,DCOILWTICO from global_quotes where date>='2026-01-01' order by date",
 'spdates':"select date from sp500_calendar where date>='2026-01-01' order by date",
 'gpr':"select date,GPRD,GPRD_ACT,GPRD_THREAT from GPR where date>='2026-01-01' order by date",
 'events':'select * from events order by date',
 'ke':"select * from nasi_checks where date>='2026-01-01' order by date",
 'cbk':"select * from cbk_evidence order by issue,date,series",
 'kes_hold':"select date,unverified from kes_exclusions where date>='2026-01-01' order by date",
 'fx':"select date,series,per_usd from fx_comparison where date>='2026-01-01' and series in ('DEXSFUS','DEXJPUS','DEXUSEU','DEXINUS') order by date,series",
 'base_news':"select date,record,source,document_tone,signed,positive,neutral,negative,time_flag,title_key,supply_match,lang,lang_conf,within_day_repeat,candidate from headlines where date in (select date from news_days where all_files=1) order by record",
 'base_batches':"select date,batch,records,titles,sha256,source from batches where ok=1 and date in (select date from news_days where all_files=1) order by batch",
 'metadata':"select series,name,provider,url,frequency,unit from series_register union select series,name,provider,url,frequency,unit from base_register order by series"
}
for name,query in queries.items():
 tab=pd.read_sql(query,c)
 assert len(tab)
 tab.to_csv(out/(name+'.csv'),index=False)
 print(name,len(tab))
(out/'db.sha256').write_text(hashlib.sha256(db.read_bytes()).hexdigest()+'  GEOSCOPE.sqlite\n')
