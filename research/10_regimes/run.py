"""Run the fixed study. Use a new output directory for each immutable replay."""
from pathlib import Path as _Path
import sys as _sys
_sys.path.append(str(_Path(__file__).resolve().parents[1] / "09_transmission/src"))
import argparse,sys,hashlib
from pathlib import Path
sys.path.insert(0,'src')
import daily,weekly,news,markets,shilling
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--sp',help='Authorised local S&P snapshot with matching checksum')
    p.add_argument('--out',default='replay')
    p.add_argument('--weekly-only',action='store_true')
    args=p.parse_args()
    for line in Path('inputs.sha256').read_text().splitlines():
        digest,file=line.split('  ')
        if hashlib.sha256(Path(file).read_bytes()).hexdigest()!=digest:raise ValueError(file)
    out=Path(args.out);out.mkdir(exist_ok=False)
    data=markets.load(args.sp)
    news.news(out)
    weekly.analyse(data,out)
    if not args.weekly_only:
        daily.reports(daily.make(data,out),out)
        shilling.check_shilling(data,out)
    print('Index included' if args.sp else 'Replay excludes SP500. Its Holm slot is retained.')
