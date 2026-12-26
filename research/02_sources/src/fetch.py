"""Optional download to a NEW folder, separate from the dated snapshot."""
import argparse
import csv
from pathlib import Path
from urllib.request import urlopen
from shutil import copyfileobj

sources={k+'.csv':'https://fred.stlouisfed.org/graph/fredgraph.csv?id='+k for k in ('DCOILBRENTEU','DGS10','DTWEXBGS','SP500','DFF')}
sources.update({'CBK_long.json':'https://api.frankfurter.dev/v2/rates?base=USD&quotes=KES&from=2015-01-01&to=2026-12-23&providers=CBK',
'Gold_check.json':'https://api.frankfurter.dev/v2/rates?base=XAU&quotes=USD&from=2015-01-01&to=2026-12-23',
'GPR.dta':'https://www.matteoiacoviello.com/gpr_files/data_gpr_daily_recent.dta',
'SF_tone.xlsx':'https://www.frbsf.org/wp-content/uploads/news_sentiment_data.xlsx',
'topics.csv':'https://huggingface.co/datasets/davidcummings/geotone-global-news-signals/resolve/main/topic_daily.csv',
'H10_dates.json':'https://www.federalreserve.gov/releases/h10/releaseDates.json'})
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    ap.add_argument('--only',choices=sorted(sources))
    ap.add_argument('--list',action='store_true')
    args=ap.parse_args()
    if args.list:
        for k,u in sources.items():print(k,u)
        raise SystemExit()
    args.folder.mkdir(exist_ok=False,parents=True)
    with open(args.folder/'log.csv','w',newline='') as out:
        log=csv.writer(out)
        log.writerow(['name','source','status'])
        for k,u in sources.items():
            if args.only and k!=args.only:continue
            tmp=args.folder/(k+'.part')
            try:
                with urlopen(u,timeout=45) as src,tmp.open('wb') as f:
                    if 'html' in src.headers.get_content_type():raise ValueError('HTML instead of data')
                    copyfileobj(src,f)
                if not tmp.stat().st_size:raise ValueError('empty file')
                tmp.rename(args.folder/k)
                log.writerow([k,u,'retrieved, check vintage'])
            except Exception as exc:
                tmp.unlink(missing_ok=True)
                log.writerow([k,u,str(exc)])
                print(k,exc)
