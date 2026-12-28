"""Fetch the predetermined issue only. No substitution with nearby times."""
from pathlib import Path as _Path
import sys as _sys
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "shared"))
import csv
from sample import parse,ThreadPoolExecutor
def times():
    """List the scheduled UTC batch identifiers for extraction."""
    with open('../config/calendar.csv') as f:
        return [r['batch'] for r in csv.DictReader(f) if r['listed_1400']=='True']
if __name__=='__main__':
    with ThreadPoolExecutor(18) as pool:list(pool.map(parse,times()))
