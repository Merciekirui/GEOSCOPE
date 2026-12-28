"""Two post-hoc, diagnostic filters. Neither proves real-time availability."""
import sys
from pathlib import Path
from experiment import *
from archive import YEARS,get,aggregate

def run_subsets(out):
    """Repeat the news comparison under narrower definitions of relevant coverage."""
    out=Path(out);n=get(YEARS,'titles')
    db=Archive();z=db.build();a=reference();match(db,z,a)
    issues=pd.read_csv(out/'issues.csv')
    tables=[];paths=[]
    for label,mask in [('geopolitical',n.geopolitical.eq(1)),('ordered_tag',n.tag_check.eq('ordered'))]:
        x=issues[['date','anchor','status']].join(aggregate(n[mask])[['hits','tone','finbert']],on='date')
        ok=x.status.eq('ok')
        x.loc[ok,'hits']=x.loc[ok,'hits'].fillna(0)
        x['log_count']=np.log1p(x.hits)
        x['quiet']=x.hits.eq(0).astype(float).where(ok)
        f,log=forecasts(db,z,a,x,0,'ridge')
        f['subset']=label
        paths.append(f)
        for year,u in f.groupby(f.end.dt.year):
            for m in ['document','headline']:
                base=(u.volume-u.target).abs()
                error=(u[m]-u.target).abs()
                d=(base-error).values
                lo,hi,p=bootstrap(d,5)
                tables.append(dict(subset=label,year=year,added=m,n=len(u),positive=u.hits.gt(0).sum(),
                    train_news_min=log.train_positive.min(),baseline=base.mean(),extended=error.mean(),
                    gain=d.mean(),gain_pct=100*d.mean()/base.mean(),low=lo,high=hi,p_one_sided=p))
    pd.DataFrame(tables).to_csv(out/'subsets.csv',index=False,float_format='%.12g')
    pd.concat(paths).to_csv(out/'subset_predictions.csv',index=False,float_format='%.12g')
if __name__=='__main__':run_subsets(sys.argv[1])
