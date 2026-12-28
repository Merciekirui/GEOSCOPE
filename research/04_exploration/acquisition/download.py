from pathlib import Path as _Path
import sys as _sys
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "shared"))
from sample import parse,ThreadPoolExecutor
import sqlite3, pathlib
db=sqlite3.connect('file:GEOSCOPE.sqlite?mode=ro',uri=True)
prior=set(i[0] for i in db.execute('select batch from batches where ok=1'))
def full():
 """List the scheduled archive batches still missing from the database."""
 return [ts for d in ('20260225','20260304','20260311','20260331','20260403','20250226') for h in range(24) for m in range(0,60,15) if (ts:=f'{d}{h:02}{m:02}00') not in prior]
if __name__=='__main__':
 with ThreadPoolExecutor(7) as pool:list(pool.map(parse,full()))
