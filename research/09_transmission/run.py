"""Run from the extracted project root. Keep private inputs and outputs outside Git."""
from pathlib import Path
import sys,argparse,hashlib
sys.path.insert(0,'src')
import markets,network,forecast,news
def main():
    """Parse the run settings and execute the analysis in dependency order."""
    p=argparse.ArgumentParser()
    p.add_argument('--sp',help='Local licensed SP500.csv snapshot')
    p.add_argument('--out',default='replay')
    args=p.parse_args()
    out=Path(args.out)
    out.mkdir(exist_ok=True)
    if any(out.iterdir()):raise SystemExit('Use a new or empty output directory')
    for row in Path('inputs.sha256').read_text().splitlines():
        digest,path=row.split('  ')
        if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=digest:raise ValueError('Input mismatch '+path)
    news.news(out)
    data=markets.load(args.sp)
    w,c=markets.describe(data,out)
    network.run(w,c,out)
    pairs=forecast.project(data,out)
    forecast.summarise(pairs,w,out)
    print('Index included' if args.sp else 'Reduced replay without the S&P 500. Five-test adjustment reserves its slot.')
if __name__=='__main__':main()
