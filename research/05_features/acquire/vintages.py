"""Download FRED vintages by the archive's own catalogue dates. Run from project root."""
from pathlib import Path
import subprocess, concurrent.futures,hashlib
import pandas as pd
d=Path('tmp/vintages')
d.mkdir(exist_ok=True,parents=True)
def fetch(day):
    """Retrieve a source observation and record its availability."""
    path=d/(day+'.csv')
    if path.exists():return
    url='https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=DCOILBRENTEU&vintage_date='+day
    raw=subprocess.run(['curl','-fsSL','--max-time','46',url],capture_output=True)
    ok=raw.returncode==0 and raw.stdout.startswith(('observation_date,DCOILBRENTEU_'+day.replace('-','')).encode())
    if ok:path.write_bytes(raw.stdout)
    print(day,ok,len(raw.stdout),flush=True)
if __name__=='__main__':
    v=pd.read_csv('input/catalogue.csv')
    days=v.loc[v.series.eq('DCOILBRENTEU') & (v.vintage>='2024-12-01'),'vintage']
    with concurrent.futures.ThreadPoolExecutor(5) as pool:list(pool.map(fetch,days[::-1]))
