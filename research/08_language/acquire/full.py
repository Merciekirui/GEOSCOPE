"""Collect three complete UTC dates separately from the fixed-issue panel."""
from pathlib import Path as _Path
import sys as _sys
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "shared"))
import sample
from pathlib import Path
import json,shutil
def full_times():
    """Enumerate the quarter-hour batches needed to cover the selected UTC days."""
    return [f'202202{day}{hour:02}{minute:02}00' for day in [22,23,24] for hour in range(24) for minute in range(0,60,15)]
if __name__=='__main__':
    sample.D=Path('full')
    sample.D.mkdir(exist_ok=True)
    for ts in full_times():
        p=Path('gkg')/(ts+'.json')
        if p.exists() and json.loads(p.read_text())['status']=='ok':shutil.copy(p,sample.D)
    with sample.ThreadPoolExecutor(7) as pool:list(pool.map(sample.parse,full_times()))
