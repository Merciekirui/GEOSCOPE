"""Collect eight complete UTC dates separately from the fixed-issue panel."""
import sample
from pathlib import Path
import json,shutil
import sys
sys.path.insert(0,'../src')
from dates import full_times
if __name__=='__main__':
    sample.D=Path('full')
    sample.D.mkdir(exist_ok=True)
    for ts in full_times():
        p=Path('gkg')/(ts+'.json')
        if p.exists() and json.loads(p.read_text())['status']=='ok':shutil.copy(p,sample.D)
    with sample.ThreadPoolExecutor(14) as pool:list(pool.map(sample.parse,full_times()))
