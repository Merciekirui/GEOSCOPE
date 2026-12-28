from pathlib import Path as _Path
import sys as _sys
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "shared"))
from sample import parse,ThreadPoolExecutor
from datetime import date,timedelta
def dates():
    """List the dates in the archive acquisition schedule."""
    for start in [date(2025,2,23),date(2026,2,20)]:
        for n in range(6 if start.year==2025 else 5):
            day=start+timedelta(days=n)
            if day!=date(2025,2,26):yield day.strftime('%Y%m%d')
def times():
    """List the scheduled UTC batch identifiers for extraction."""
    return [f'{day}{h:02}{m:02}00' for day in dates() for h in range(24) for m in range(0,60,15)]
if __name__=='__main__':
    with ThreadPoolExecutor(11) as t:list(t.map(parse,times()))
