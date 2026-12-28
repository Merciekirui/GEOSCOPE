"""Reproduce audit in a new directory. No network calls."""
import argparse,sys,hashlib
from pathlib import Path
sys.path.insert(0,'src')
import metrics,prices,cross,checks,news
def main():
    """Parse the run settings and execute the analysis in dependency order."""
    p=argparse.ArgumentParser()
    p.add_argument('--sp',help='Local SP500 snapshot matching the transmission digest')
    p.add_argument('--out',default='replay')
    a=p.parse_args()
    for s in Path('inputs.sha256').read_text().splitlines():
        h,f=s.split('  ')
        if hashlib.sha256(Path(f).read_bytes()).hexdigest()!=h:raise ValueError(f)
    out=Path(a.out);out.mkdir(exist_ok=False)
    news.news(out)
    checks.oil(out)
    prices.replay(out)
    metrics.recalc(out)
    metrics.stress(out)
    cross.cross(out,a.sp)
    checks.verify(out)
    print('Index independently refitted.' if a.sp else 'Index uses saved aggregate inference only. No index-specific delay rerun.')
if __name__=='__main__':main()
