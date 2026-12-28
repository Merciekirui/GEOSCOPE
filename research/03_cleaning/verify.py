"""Run on Python 3.12. An optional argument checks a rebuilt directory."""
import sys,sqlite3,hashlib,tempfile,subprocess
from pathlib import Path
import pandas as pd
from build import features,clock,key,ROOT,check_inputs
if not __debug__:raise RuntimeError('Assertions required')
def unit():
 """Check the calculations on small examples that need no provider data."""
 a=pd.Series(range(1,41),dtype=float)
 m=features(a,a.notna())
 a.iloc[29:]=70
 later=features(a,a.notna())
 assert m.lag22.iloc[29]==later.lag22.iloc[29]
 assert m.next_abs_move.iloc[29]!=later.next_abs_move.iloc[29]
 mask=a.notna();mask.iloc[20]=False
 assert features(a,mask).magnitude.iloc[20:22].isna().all()
 assert abs(features(pd.Series([4.2,4.27]),[True,True],True).magnitude.iloc[-1]-7)<1e-9
 d=pd.Series(['2026-01-20','2026-07-20'])
 assert list(clock(d,'15:30','America/New_York').str[11:16])==['20:30','19:30']
 assert list(clock(d,'15:30','Africa/Nairobi').str[11:16])==['12:30','12:30']
 assert key('https://www.example.org/a?utm_medium=ab#x')==key('https://example.org/a')
 print('Arithmetic, gap, timing and URL checks passed.')
def verify(path):
 """Validate the recorded outputs against the expected sample and arithmetic."""
 c=sqlite3.connect((path/'GEOSCOPE.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
 def one(q):
     """Return the first scalar value of a verification query."""
     return c.execute(q).fetchone()[0]
 assert one('pragma integrity_check')=='ok'
 assert one('select count(*) from nairobi')==201048
 assert one('select count(*) from nairobi_excluded')==140
 assert one('select count(*) from axys where text_differs')==2
 assert one('select count(*) from market_history where status!="observed" and magnitude is not null')==0
 assert one('select count(*) from dollar_asof_day where issue>=day or observed>=issue')==0
 assert one('select count(*) from production_history where forecast=1')==0
 assert one('select count(*) from strict_candidates')==0
 assert one('select count(*) from news_days where all_files')==8
 assert one('select count(*) from headlines where candidate and signed is null')==0
 assert one('select count(*) from headlines where candidate')==4645
 assert one('select count(*) from batches where ok=1')==1350
 assert one('select count(*) from news_days where received=0 and screened is not null')==0
 assert one('select count(*) from yield_checks where status="match"')==2994
 assert one('select sum(any_screened) from date_coverage')==209
 assert one('select sum(multiple_sources) from date_coverage')==206
 assert one('select count(*) from market_history where feed="AXYS" and date="2026-08-14" and screened_value is null')==1
 assert one('select count(*) from fx_vintages where date="2026-08-03" and series="DTWEXBGS"')==2
 for t,n in c.execute('select object,rows from contents'):
  assert t.replace('_','').isalnum() and one('select count(*) from "'+t+'"')==n,t
 print('Verified database, registered row counts, version controls and exclusions.')
 c.close()
def rebuild():
 """Regenerate the database in a temporary directory and compare the exported tables."""
 with tempfile.TemporaryDirectory() as folder:
  new=Path(folder)/'result'
  subprocess.run([sys.executable,str(ROOT/'build.py'),str(new)],check=True)
  verify(new)
  def hashes(p):
      """Map each exported CSV filename to its SHA-256 digest."""
      return {x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in p.glob('*.csv')}
  assert hashes(new)==hashes(ROOT/'output')
  db=sqlite3.connect(str(new/'GEOSCOPE.sqlite'))
  db.execute('ATTACH DATABASE ? AS original',(str(ROOT/'output'/'GEOSCOPE.sqlite'),))
  tables=[x[0] for x in db.execute("select name from main.sqlite_master where type='table'")]
  for name in tables:
   assert name.replace('_','').isalnum()
   for left,right in [('main','original'),('original','main')]:
    assert not db.execute(f'SELECT rowid,* FROM {left}."{name}" EXCEPT SELECT rowid,* FROM {right}."{name}" LIMIT 1').fetchone(),name
  db.close()
  print('Reproduced every exported CSV and matched all',len(tables),'tables.')
if __name__=='__main__':
 unit()
 if '--unit' not in sys.argv:
  check_inputs();verify(ROOT/'output')
  if '--rebuild' in sys.argv:rebuild()
