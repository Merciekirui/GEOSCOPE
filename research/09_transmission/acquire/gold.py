"""Extend the existing Forexite 17:00 archive clock rule without changing the 2026 feed."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess,zipfile,hashlib,io
import pandas as pd
D=Path('tmp/gold')
D.mkdir(parents=True,exist_ok=True)
def get(day):
    """Read the named observations from the relevant input or results files."""
    d=day.date()
    url=d.strftime('https://www.forexite.com/free_forex_quotes/%Y/%m/%d%m%y.zip')
    p=D/f'{d}.zip'
    digest=''
    try:
        raw=p.read_bytes() if p.exists() else subprocess.run(['curl','-fsSL','--max-time','35',url],check=True,capture_output=True).stdout
        digest=hashlib.sha256(raw).hexdigest()
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            bars=[a.split(b',') for a in z.read(z.namelist()[0]).splitlines() if a.startswith(d.strftime('XAUUSD,%Y%m%d,').encode())]
        if not p.exists():p.write_bytes(raw)
        quotes=[float(a[-1]) for a in bars if a[2]==b'170000']
        status='flat' if len(set(a[-1] for a in bars))==1 else 'ok' if len(quotes)==1 else 'missing reference'
        return d,quotes[0] if status=='ok' else None,len(bars),status,digest,url
    except Exception as exc:return d,None,0,type(exc).__name__,digest,url
if __name__=='__main__':
    with ThreadPoolExecutor(8) as pool:
        x=pd.DataFrame(pool.map(get,pd.bdate_range('2023-12-18','2025-12-31')),columns='date value bars status sha256 url'.split())
    x.to_csv('input/gold.csv',index=False)
    print(x.status.value_counts())
