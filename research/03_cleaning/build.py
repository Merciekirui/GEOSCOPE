"""Create a fresh private GEOSCOPE research database from local frozen extracts."""
import hashlib, json, sqlite3, sys, re, io
from pathlib import Path
from zipfile import ZipFile
from urllib.parse import urlsplit,parse_qsl,urlencode
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parent
T=ROOT/'supplement'
def sha(p):
    """Return the SHA-256 digest of a local file."""
    return hashlib.sha256(p.read_bytes()).hexdigest()
def check_inputs():
 """Verify the input files against their recorded fingerprints before building."""
 for line in (ROOT/'inputs.sha256').read_text().splitlines():
  h,f=line.split('  ',1)
  if sha(ROOT/f)!=h:raise ValueError('Input changed: '+f)
def utc(s):
 """Convert the supplied timestamps to a common UTC clock."""
 return pd.to_datetime(s,utc=True,format='mixed').dt.strftime('%Y-%m-%dT%H:%M:%S.%fZ')
def source(f,**kw):
    """Read a supplementary table with the supplied parsing options."""
    return pd.read_csv(T/(f+'.csv'),low_memory=False,**kw)
def archive(which):
 """Open the requested source archive and return a reader for its tables."""
 z=ZipFile(ROOT/'inputs'/('GEOSCOPE_'+which+'_Private.zip'))
 def get(name,**kw):
  """Read the named observations from the relevant input or results files."""
  b=z.read('GEOSCOPE_'+which+'/'+name)
  return pd.read_csv(io.BytesIO(b),low_memory=False,**kw)
 return get
def A(n,**kw):
    """Read a table from the initial acquisition archive."""
    return first('data/'+n+'.csv',**kw)
def E(n,**kw):
    """Read a table from the extended acquisition archive."""
    return second('data/'+n+'.csv',**kw)
def put(name,frame,keys=None,export=False):
 """Store a named table in the current build."""
 frame.to_sql(name,db,index=False,if_exists='fail',chunksize=5000)
 if keys:
  if frame[keys].isna().any().any():raise ValueError('Empty key in '+name)
  db.execute('CREATE UNIQUE INDEX ix_'+name+' ON '+name+' ('+','.join('"'+k+'"' for k in keys)+')')
 if export:frame.to_csv(out/(name+'.csv'),index=False,float_format='%.10g')
def sql(q):
    """Fetch the query result from the research database as a data frame."""
    return pd.read_sql(q,db)
def stage(d):
 """Assign dates to the study periods used to separate development and evaluation."""
 return np.select([d<'2024-01-01',d<'2026-01-01',d<'2026-02-28',d<'2026-04-01'],['development','validation','before','shock'],default='later')
def dates(s):
    """Format calendar dates as year, month and day."""
    return s.dt.strftime('%Y-%m-%d')
def clock(d,t,zone):
 """Localise the observation time and reject ambiguous clocks before conversion to UTC."""
 return pd.to_datetime(d+' '+t).dt.tz_localize(zone,nonexistent='raise',ambiguous='raise').dt.tz_convert('UTC').dt.strftime('%Y-%m-%dT%H:%M:%SZ')
def kenya():
 """Assemble the Kenyan market records while preserving source identifiers."""
 k=E('Nairobi',dtype=str,keep_default_na=False)
 k.insert(0,'source_row',np.arange(1,len(k)+1))
 adj=source('adjustments')
 k=k.merge(adj,on=['source_row','date','code'],how='left',validate='one_to_one')
 assert k.vendor_adjusted.count()==len(adj)
 t=pd.to_datetime(k.date,errors='coerce')
 bad=t.isna()|(t.dt.weekday>4)|(t.dt.year!=k.file_year.astype(int))|k.code.eq('')
 exact=k.duplicated(['date','code','security','quote','prior','volume','file_year','raw_date'])
 conflict=k[~bad&~exact].duplicated(['date','code'],keep=False).reindex(k.index,fill_value=False)
 k['reason']=np.select([bad,exact,conflict],['invalid date or key','duplicate','key conflict'],default='')
 put('nairobi_excluded',k[k.reason!=''],['source_row'],True)
 k=k[k.reason==''].drop(columns=['reason','raw_date']).sort_values(['code','date'])
 for c in ['quote','prior','volume']:
  k[c]=pd.to_numeric(k[c].str.replace(',','',regex=False),errors='coerce')
 k['has_volume']=k.volume.gt(0)
 k['reported_price_move_pct']=100*k.groupby('code').quote.pct_change(fill_method=None)
 k['gap_days']=pd.to_datetime(k.date).groupby(k.code).diff().dt.days
 k['large_move']=k.reported_price_move_pct.abs().ge(20)
 k['prior_mismatch']=(k.prior-k.groupby('code').quote.shift()).abs()>.005
 acts=source('actions')
 put('corporate_events',acts,['code','reported_period'])
 k['action_review']=False
 for a in acts.itertuples():
  # The regulator dates a corporate event, not necessarily its ex-date. Screen the month and next two.
  m=pd.Period(a.reported_period[:7],freq='M')
  k.loc[k.code.eq(a.code)&k.date.str[:7].between(str(m),str(m+2)),'action_review']=True
 put('nairobi',k,['date','code'])
 put('nairobi_flags',k[k.large_move|k.prior_mismatch|k.action_review],export=True)
 t=source('axys');t['reported_at_utc']=utc(t.page_time)
 t['reported_at_eat']=pd.to_datetime(t.page_time,utc=True,format='mixed').dt.tz_convert('Africa/Nairobi').astype(str)
 t['text_differs']=t.prose.notna()&((t.prose-t.nasi).abs()>.005)
 put('axys',t,['date'])
 p=second('audit/NASI_comparison.csv').set_index('date')
 cross=pd.concat([p.quote.rename('wanjawa'),p.cbk,t.set_index('date').nasi.rename('axys'),source('kenyastocks').set_index('date').nasi.rename('kenyastocks')],axis=1).sort_index()
 cross=cross.loc['2026-01-01':].copy()
 cross['sources']=cross.count(axis=1)
 vals=cross.iloc[:,:4]
 cross['spread']=vals.max(axis=1)-vals.min(axis=1)
 cross['disputed']=cross.spread>.005
 cross['cbk_conflict']=cross.index.isin(first('audit/CBK_exceptions.csv').query("series=='NASI' and reason.str.contains('conflicting')",engine='python').date)
 cross['hold']=cross.disputed|cross.cbk_conflict
 cross['agreement']=cross.sources.ge(2)&~cross.hold
 put('nasi_checks',cross.rename_axis('date').reset_index(),['date'],True)
 put('cbk_evidence',A('CBK_evidence'))
 put('cbk_exclusions',first('audit/CBK_exceptions.csv'))
 put('kenya_closures',E('Kenya_closures'))
 sessions=second('audit/Session_evidence.csv')
 put('nairobi_session_evidence',sessions,['date'])
 return cross,p,sessions
def releases():
 """Build the release history used to check when each observation was available."""
 h=E('H10').rename(columns={'quote':'as_published'})
 wide=E('Markets')
 put('global_quotes',wide,['date'])
 # Standardise the FX direction to currency units per USD, retaining provider-native levels separately.
 convention=h.drop_duplicates('series').set_index('series').country.str.startswith('*')
 fx=wide.set_index('date')[convention.index].dropna(how='all')
 assert fx.min().min()>0
 fx.loc[:,convention[convention].index]=1/fx.loc[:,convention[convention].index]
 tidy=fx.rename_axis(columns='series').stack(future_stack=True).rename('per_usd').reset_index()
 tidy['move_pct']=tidy.groupby('series').per_usd.pct_change(fill_method=None)*100
 put('fx_comparison',tidy,['series','date'])
 v=h.merge(wide.melt('date',var_name='series',value_name='current_download'),on=['series','date'],validate='many_to_one')
 dollar=A('H10_issues').merge(A('DTWEXBGS'),on='date',how='left').rename(columns={'url':'source','DTWEXBGS':'current_download'})
 dollar['series']='DTWEXBGS'
 v=pd.concat([v,dollar],ignore_index=True).sort_values(['series','date','issue'])
 v['version']=v.groupby(['series','date']).cumcount()+1
 v['changed_from_previous']=v.groupby(['series','date']).as_published.diff().abs().gt(.00001)
 v['differs_from_download']=(v.as_published-v.current_download).abs()>.00001
 v['issue_lag_days']=(pd.to_datetime(v.issue)-pd.to_datetime(v.date)).dt.days
 v['available_at_utc']=None
 put('fx_vintages',v,['series','date','issue'])
 put('revision_checks',v[v.changed_from_previous|v.differs_from_download],export=True)
 put('daily_usd_index',A('DTWEXBGS'),['date'])
 put('weekly_supply',second('audit/Supply_release_map.csv'),['date'])
 s=E('STEO')
 assert (s.forecast==(s.month.str[:7].str.replace('-','').astype(int)>s.historical_through)).all()
 put('oil_editions',s,['series','month','issue'])
 put('shipping',E('PortWatch'),['portid','date'])
 for n in ['GPR','DFF','SF_tone','events','energy-security','israel-iran','H10_dates']:
  put(n.replace('-','_'),A(n))
 # Select the latest published edition strictly before each calendar day. Preserve the age.
 rows=[]
 for date in pd.date_range('2026-01-01','2026-12-24').strftime('%Y-%m-%d'):
  past=dollar[dollar.issue<date].sort_values(['date','issue']).drop_duplicates('date',keep='last')
  if len(past)<2:continue
  a,z=past.iloc[-2],past.iloc[-1]
  rows.append([date,a.date,z.date,z.issue,z.as_published,abs(z.as_published/a.as_published-1)*100,(pd.Timestamp(date)-pd.Timestamp(z.date)).days])
 put('dollar_asof_day',pd.DataFrame(rows,columns=['day','previous','observed','issue','level','abs_move_pct','age_days']),['day'],True)
 db.executescript("""
 CREATE VIEW production_history AS SELECT * FROM oil_editions WHERE forecast=0;
 CREATE VIEW release_changes AS SELECT * FROM fx_vintages WHERE changed_from_previous=1;
 """)
def key(url):
 """Canonicalise a story URL so tracking parameters do not inflate article counts."""
 u=urlsplit(url)
 args=[(k,v) for k,v in parse_qsl(u.query,keep_blank_values=True) if not k.lower().startswith('utm_') and k.lower() not in ('fbclid','gclid')]
 return u.netloc.lower().removeprefix('www.')+u.path.rstrip('/')+'?'+urlencode(sorted(args))
def news():
 """Assemble the available news records and summarise their coverage."""
 def stack(n,**kw):
  """Combine initial and additional batches and retain their source labels."""
  return pd.concat([E(n,**kw).assign(part='initial'),source(n,**kw).assign(part='extension')],ignore_index=True)
 b=stack('Batches',dtype={'batch':str}).sort_values('batch')
 b['date']=pd.to_datetime(b.batch,format='%Y%m%d%H%M%S').dt.strftime('%Y-%m-%d')
 b['ok']=b.status.eq('ok')
 put('batches',b,['batch'])
 n=stack('Headlines',dtype={'batch':str,'publisher_tag':str},keep_default_na=False)
 f=stack('FinBERT')
 assert f.record.is_unique and f.record.isin(n.record).all()
 assert np.allclose(f.positive+f.negative+f.neutral,1) and np.allclose(f.signed,f.positive-f.negative)
 n=n.merge(f,how='left',on=['record','part'],validate='one_to_one').sort_values(['batch','record'])
 assert n.signed.count()==len(f) and n.batch.isin(b[b.ok].batch).all()
 assert b.keywords.sum()==len(n)
 t=pd.to_datetime(n.batch,format='%Y%m%d%H%M%S',utc=True)
 pub=pd.to_datetime(n.publisher_tag,format='%Y%m%d%H%M%S',utc=True,errors='coerce')
 n['date']=dates(t);n['batch_utc']=t.dt.strftime('%Y-%m-%dT%H:%M:%SZ')
 n['time_flag']=np.select([pub.isna(),pub>t],['missing or invalid','after batch'],default='not later, unverified')
 n['url_key']=n.url.map(key)
 n['within_day_repeat']=n.duplicated(['date','url_key'])|n.duplicated(['date','title_key'])
 n['candidate']=n.supply_match&n.lang.eq('en')&n.lang_conf.ge(.90)&~n.within_day_repeat
 extra=source('additional_scores').set_index('record')
 assert extra.index.is_unique and set(extra.index)==set(n.loc[n.candidate&n.signed.isna(),'record'])
 assert np.allclose(extra.positive+extra.negative+extra.neutral,1) and np.allclose(extra.signed,extra.positive-extra.negative)
 n['rescored_for_day']=n.record.isin(extra.index)
 for col in ['positive','negative','neutral','signed']:
  n[col]=n[col].fillna(n.record.map(extra[col]))
 assert n[n.candidate].signed.notna().all()
 n['ready_at_utc']=None
 n['cross_score']=n.signed.where(n.candidate)
 put('headlines',n,['record'])
 a=b.groupby('date').agg(checked=('batch','size'),received=('ok','sum'),records=('records',lambda x:x.sum(min_count=1)),titles=('titles',lambda x:x.sum(min_count=1)),keywords=('keywords',lambda x:x.sum(min_count=1)))
 good=n[n.candidate]
 r=good.groupby('date').agg(screened=('record','size'),gkg_mean=('document_tone','mean'),finbert_n=('signed','count'),finbert_mean=('signed','mean'))
 day=a.join(r)
 # Count zero only among sampled records with readable titles. This does not establish a quiet day.
 for c in ['screened','finbert_n']:day.loc[day.titles.gt(0),c]=day.loc[day.titles.gt(0),c].fillna(0)
 day['all_files']=day.received.eq(96)
 day['log_sample_count']=np.log1p(day.screened)
 day['strict_quiet']=None
 day['phase']=stage(day.index)
 put('news_days',day.reset_index(),['date'],True)
 put('gdelt_inventory',A('GKG_index'),['date'])
 # Keep the blind set free of review notes. Practice notes are assistant readings only.
 practice=pd.read_json(io.BytesIO(ZipFile(ROOT/'inputs/GEOSCOPE_Extended_Private.zip').read('GEOSCOPE_Extended/audit/Practice.jsonl')),lines=True)
 review=source('practice_notes').merge(practice[['record','title']],left_on='row',right_index=True,validate='one_to_one')
 review=review.merge(n[['record','title','supply_match','candidate','signed']],on=['record','title'],validate='one_to_one')
 assert len(review)==40
 put('practice_review',review,['record'])
 put('practice_summary',review.groupby(['relevance','supply_match']).size().reset_index(name='examples'),export=True)
 print('news',len(n),len(f),n.candidate.sum(),day.all_files.sum(),n[n.signed.notna()].time_flag.value_counts().to_dict())
def features(v,mask,yield_series=False):
 """Compute trailing measures without filling missing observations across dates."""
 # Each close and its predecessor must survive screening. Only consecutive reference rows enter the proxy.
 x=v.where(mask)
 delta=x.diff()*100 if yield_series else (x/x.shift(1)-1)*100
 frame=pd.DataFrame({'observed_value':v,'screened_value':x,'move':delta,'magnitude':delta.abs()})
 # This is a retrospective history ending one row before the interval starts. It has no availability claim.
 m=frame.magnitude.shift(1)
 frame['lag1']=m
 for length in [5,22]:frame['lag'+str(length)]=m.rolling(length,min_periods=length).mean()
 frame['next_abs_move']=frame.magnitude.shift(-1)
 return frame
def markets(cross,p,sessions):
 """Assemble the series on their respective observation calendars."""
 y=source('treasury')
 dgs=A('DGS10')
 chk=y.merge(dgs,how='outer',on='date',validate='one_to_one')
 chk['status']=np.where(chk.DGS10.isna(),'Treasury only',np.where((chk.us10y-chk.DGS10).abs()<1e-7,'match','review'))
 assert chk.status.eq('match').sum()==len(dgs)
 put('yield_checks',chk,['date'])
 gold=A('Forexite')
 put('gold_evidence',gold,['date'])
 put('gold_comparison',first('audit/Gold_comparison.csv'),['date'])
 put('kes_exclusions',first('audit/FX_exceptions.csv'))
 put('kes_checks',first('audit/FX_comparison.csv'))
 ny=A('XNYS').set_index('date')
 sp=A('SP500_dates').date
 assert set(sp)==set(ny.loc[sp.min():sp.max()].index)
 c=pd.DataFrame(index=pd.date_range('2015-01-01','2026-12-24').strftime('%Y-%m-%d')).rename_axis('date')
 c['phase']=stage(c.index)
 c=c.join(ny.rename(columns={'open':'nyse_open_utc','close':'nyse_close_utc'}))
 c['nyse_status']=np.select([c.index>ny.index.max(),c.nyse_close_utc.notna()],['outside coverage','model session'],default='model closed')
 c=c.join(sessions.set_index('date')[['coverage','provider','review']].add_prefix('nairobi_'))
 c['nasi_reported']=c.index.isin(cross.index)
 c['nasi_hold']=c.index.isin(cross[cross.hold].index)
 put('calendar',c.reset_index(),['date'])
 bdays=c.index[pd.to_datetime(c.index).weekday<5]
 vol=sessions[sessions.active.gt(0)].date
 Nairobi=sorted(set(vol)|set(cross.index))
 # Never calculate a return across a provider change. Each source has its own dated series.
 parts=[]
 def series(code,feed,v,unit,axis=None,hold=(),axis_type='weekday proxy'):
  """Align the relevant price observations and retain their original units."""
  if axis is None:axis=bdays
  idx=pd.Index(axis)
  idx=idx[(idx>=v.index.min())&(idx<=v.index.max())]
  if not set(v.dropna().index)<=set(idx):raise ValueError(feed)
  v=v.reindex(idx)
  blocked=v.index.isin(hold)
  mask=v.notna()&~blocked
  r=features(v,mask,code=='US10Y')
  r['market']=code;r['feed']=feed;r['axis']=axis_type;r['unit']=unit
  r['date']=idx;r['next_reference_date']=r.date.shift(-1)
  r['status']=np.select([v.isna(),blocked],['no observation','held'],default='observed')
  r['phase']=stage(r.date)
  r['reference_utc']=None
  if feed=='Forexite':r['reference_utc']=clock(r.date,'17:00','Etc/GMT-1')
  if feed=='Treasury':r['reference_utc']=clock(r.date,'15:30','America/New_York')
  if feed=='AXYS':r['report_utc']=r.date.map(sql('SELECT date,reported_at_utc FROM axys').set_index('date').reported_at_utc)
  r['available_at_utc']=None
  r['audited']=0
  parts.append(r)
 series('BRENT','EIA',A('DCOILBRENTEU').set_index('date').DCOILBRENTEU,'USD/bbl')
 series('US10Y','Treasury',y.set_index('date').us10y,'per cent, moves in bp',y.date,axis_type='Treasury quote dates')
 series('XAUUSD','Forexite',gold.set_index('date').xauusd,'USD/troy oz')
 series('USDKES','Frankfurter_CBK',E('FX_prior').set_index('date').usd_kes,'KES/USD')
 series('USDKES','CBK',E('CBK').set_index('date').USDKES,'KES/USD',hold=first('audit/FX_exceptions.csv').date)
 hold=set(cross[cross.hold].index)|{'2015-08-27'}
 for key,feed in [('wanjawa','Wanjawa'),('cbk','CBK'),('axys','AXYS'),('kenyastocks','KenyaStocks')]:
  vals=p.quote.dropna() if key=='wanjawa' else cross[key].dropna()
  series('NASI',feed,vals,'index points',Nairobi,hold,'observed Nairobi dates')
 series('CONTROL','Dollar',A('DTWEXBGS').set_index('date').DTWEXBGS,'index points')
 f=pd.concat(parts,ignore_index=True)
 f['feature_complete']=f[['lag1','lag5','lag22','next_abs_move']].notna().all(axis=1)
 put('market_history',f,['market','feed','date'])
 put('sp500_calendar',ny.loc[sp].rename_axis('date').reset_index(),['date'])
 r=f.groupby(['market','feed']).agg(first=('date','min'),last=('date','max'),axis_rows=('date','size'),observed=('observed_value','count'),retained=('screened_value','count'),moves=('move','count'),history_pairs=('feature_complete','sum'),strict=('audited','sum')).reset_index()
 r['held']=r.observed-r.retained;r['unobserved_axis_rows']=r.axis_rows-r.observed
 put('market_summary',r,export=True)
 cc=E('previous').set_index('date')
 s=second('audit/Sensitivity.csv').set_index('date')
 g=cc[['six_present','SP500_dates','DCOILBRENTEU','DGS10','Forexite','USDKES','NASI']].copy()
 g['old_alternative']=s.possible
 def has(market):
     """Mark dates with a screened observation for the requested market."""
     return g.index.isin(f[(f.market==market)&f.screened_value.notna()].date)
 g['kes_screened']=has('USDKES');g['nasi_screened']=has('NASI')
 base=g[['SP500_dates','DCOILBRENTEU','DGS10','Forexite']].all(axis=1)&g.kes_screened
 g['any_screened']=base&g.nasi_screened
 g['multiple_sources']=base&g.index.isin(cross[cross.agreement].index)
 g['strict']=0
 put('date_coverage',g.reset_index(),['date'],True)
 put('monthly_coverage',g.groupby(g.index.str[:7].rename('month')).sum().reset_index(),['month'],True)
 print(r[['market','feed','retained','moves','history_pairs']].to_string(index=False))
 print(g.sum().to_dict())
 db.executescript("""CREATE VIEW descriptive_features AS
 SELECT market,feed,date,next_reference_date,phase,lag1,lag5,lag22,next_abs_move FROM market_history WHERE feature_complete=1;
 CREATE VIEW strict_candidates AS SELECT * FROM market_history WHERE audited=1 AND available_at_utc IS NOT NULL;
 CREATE VIEW market_alerts AS SELECT * FROM market_history WHERE abs(move)>=CASE WHEN market='US10Y' THEN 20 ELSE 10 END;
 """)
def main():
 """Build the cleaned market and news database and export its summary tables."""
 global db,out,first,second
 if not __debug__:raise RuntimeError('Assertions must be enabled')
 check_inputs()
 out=Path(sys.argv[1] if len(sys.argv)>1 else 'output')
 out.mkdir(parents=True,exist_ok=False)
 first=archive('Audit');second=archive('Extended')
 db=sqlite3.connect(out/'GEOSCOPE.sqlite')
 db.execute('PRAGMA user_version=3')
 x,p,s=kenya()
 releases()
 markets(x,p,s)
 news()
 for nm,fn in [('series_register','audit/Register.csv'),('provider_sources','Sources.csv'),('kenya_sources','Kenya_sources.csv')]:put(nm,second(fn))
 put('base_register',first('audit/register.csv'))
 meta=[]
 for (table,) in db.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view') ORDER BY name").fetchall():
  meta.append([table,db.execute('SELECT count(*) FROM "'+table+'"').fetchone()[0],', '.join(a[1] for a in db.execute('PRAGMA table_info("'+table+'")'))])
 put('contents',pd.DataFrame(meta,columns=['object','rows','fields']),['object'],True)
 db.commit()
 assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
 db.close()
 print('Database intact',len(meta),'objects plus contents')
if __name__=='__main__':main()
