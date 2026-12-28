"""GEOSCOPE. Run from the project root. Only non-missing consecutive observations form a move."""
from pathlib import Path
from itertools import combinations
import warnings,sys,os,hashlib
import pandas as pd
import numpy as np
from scipy.stats import spearmanr,levene,jarque_bera
from statsmodels.stats.diagnostic import acorr_ljungbox,het_arch
from statsmodels.tsa.stattools import adfuller,kpss
from statsmodels.tools.sm_exceptions import InterpolationWarning
D=Path('data')
O=Path(os.getenv('RESULTS','results'))
periods=['Before','Shock','Later','All']
def read(n):
    """Read the requested input table with its recorded column names."""
    return pd.read_csv(D/(n+'.csv'))
def save(n,df):
    """Write the named results table to the output directory."""
    df.to_csv(O/(n+'.csv'),index=False,float_format='%.10g')
def phase(d):
    """Identify the observations before, during and after the March event window."""
    return np.where(d<'2026-02-28','Before',np.where(d<'2026-04-01','Shock','Later'))
def subset(g,w):
    """Restrict the panel to the selected event period or keep every observation."""
    return g if w=='All' else g[g.phase==w]
def moves(level,yield_series=False):
    """Calculate adjacent price movements or changes in yields in their own units."""
    return 100*level.diff() if yield_series else 100*(level/level.shift()-1)
def series():
    """Collect the market and Kenyan bulletin series for exploratory comparisons."""
    m=read('market')
    a=read('cbk')
    b=read('bulletins')
    old=set(zip(a.series,a.date))
    b['new_pair']=[i not in old for i in zip(b.series,b.date)]
    assert b[b.new_pair].drop_duplicates(['series','date']).groupby('series').size().tolist()==[43,43]
    u=pd.concat([a,b],ignore_index=True)
    # A date printed more than 18 days before issue was excluded in the cleaning protocol.
    age=(pd.to_datetime(u.issue)-pd.to_datetime(u.date)).dt.days
    u['in_range']=age.between(0,18)
    save('bulletin_ledger',u)
    k=read('ke').set_index('date')
    cc=u[u.in_range].groupby(['series','date']).value.agg(['min','max'])
    h=m[m.feed=='Frankfurter_CBK'].set_index('date').screened_value
    ex={}
    for key in ['NASI','USDKES']:
        g=cc.loc[key].copy()
        if key=='NASI':
            g=g.join(k[['wanjawa','kenyastocks','axys','hold']],how='outer')
            conflict=g.drop(columns='hold').max(axis=1)-g.drop(columns='hold').min(axis=1)>1e-7
            bad=conflict|g.hold.eq(1)
        else:
            g=g.join(h.rename('long_rate'),how='outer')
            bad=(g.max(axis=1)-g.min(axis=1)>1e-7)|g.index.isin(read('kes_hold').date)
        g['exclude']=bad
        ex[key]=set(g.index[bad])
        save('reconcile_'+key,g.reset_index())
        # For a separate CBK-only comparison, retain the same reference grid.
        ref=m[(m.market==key)&(m.feed=='CBK')].set_index('date').index
        t=g['min'].where(~bad).reindex(ref)
        yield key+'_CBK',t
    for feed,name in [('EIA','Brent'),('Treasury','US10Y'),('Forexite','Gold'),('Frankfurter_CBK','USDKES'),('KenyaStocks','NASI'),('AXYS','NASI_AXYS'),('Wanjawa','NASI_Wanjawa'),('Dollar','USDindex')]:
        r=m[m.feed==feed].set_index('date')
        level=r.screened_value
        assert np.allclose(moves(level,name=='US10Y')[1:],r.move[1:],equal_nan=True)
        yield name,level.mask(level.index.isin(ex.get(r.market.iloc[0],set())))
    q=read('wti').set_index('date').DCOILWTICO
    for s in [q,*[v.set_index('date').per_usd.rename(k) for k,v in read('fx').groupby('series')]]:
        key={'DCOILWTICO':'WTI','DEXINUS':'INR','DEXJPUS':'JPY','DEXSFUS':'ZAR','DEXUSEU':'EUR'}[s.name]
        yield key,s.reindex(pd.bdate_range('2026-01-01',s.index.max()).strftime('%Y-%m-%d')).rename_axis('date')
def panel(name,level):
    """Convert one level series into a dated panel of market moves."""
    assert level.index.is_unique and level.index.is_monotonic_increasing and (level.dropna()>0).all()
    t=pd.DataFrame({'date':level.index,'level':level.values,'change':moves(level,name=='US10Y').values})
    t['start']=t.date.shift()
    t['phase']=phase(t.date)
    t['market']=name
    t['abs_move']=t.change.abs()
    assert t.change.notna().equals(t.level.notna()&t.level.shift().notna())
    return t
def summarise(x):
    """Report sample sizes and estimates separately for each comparison."""
    stats=[]
    for name,t in x.items():
        for w in periods:
            g=subset(t,w)
            lev=g.dropna(subset=['level'])
            if lev.empty:continue
            z=g.change.dropna()
            last=lev.iloc[-1]
            first=lev.iloc[0]
            stats.append(dict(market=name,phase=w,quotes=len(lev),n=len(z),first=first.date,last=last.date,
                high_date=lev.loc[lev.level.idxmax(),'date'],high=lev.level.max(),low=lev.level.min(),avg_level=lev.level.mean(),
                mean_change=z.mean(),sd=z.std(),mean_abs=z.abs().mean(),median_abs=z.abs().median(),p90_abs=z.abs().quantile(.9),
                max_abs=z.abs().max(),max_date=g.loc[z.abs().idxmax(),'date'],zeros=z.eq(0).sum()))
    save('windows',pd.DataFrame(stats))
    event=[]
    for name,t in x.items():
        r=t.set_index('date').level
        for end in ['2026-03-02','2026-03-06','2026-03-11','2026-03-31','2026-04-30','2026-12-18']:
            a=r.get('2026-02-27',np.nan)
            b=r.get(end,np.nan)
            event.append([name,end,a,b,100*(b-a if name=='US10Y' else b/a-1)])
    save('event',pd.DataFrame(event,columns=['market','end','feb27','end_level','change']))
def pairs(x,sp=False):
    """Match markets by date before calculating their joint statistics."""
    rows=[];roll=[]
    for a,b in combinations(x,2):
        if sp!=('SP500' in (a,b)):continue
        j=x[a].merge(x[b],on=['start','date','phase'],validate='1:1').dropna(subset=['change_x','change_y'])
        for w in periods:
            g=subset(j,w)
            if len(g)<8:continue
            l,r=g.change_x,g.change_y
            keep=l.abs().ne(l.abs().max())
            rows.append([a,b,w,len(g),g.date.min(),g.date.max(),l.corr(r),l.abs().corr(r.abs()),spearmanr(l,r).statistic,l[keep].corr(r[keep])])
        if a=='Brent' and not sp:
            for absolute in [False,True]:
                l,r=j.change_x,j.change_y
                if absolute:l,r=l.abs(),r.abs()
                v=l.rolling(20).corr(r)
                for st,en,val in zip(j.date.shift(19),j.date,v):
                    if np.isfinite(val):roll.append([b,'absolute' if absolute else 'signed',st,en,val])
    frame=pd.DataFrame(rows,columns=['a','b','phase','n','first','last','pearson','absolute','spearman','omit_largest_a'])
    if not sp:save('rolling',pd.DataFrame(roll,columns=['market','type','first_end','date','r']))
    return frame
def diagnostics(x):
    """Check the distribution and time dependence of the observed series."""
    rows=[];path=[]
    for name in ['Brent','WTI','NASI','USDKES','Gold','US10Y']:
        t=x[name]
        for kind in ['level','change']:
            s=t[kind].dropna()
            with warnings.catch_warnings():
                warnings.simplefilter('ignore',InterpolationWarning)
                ad=adfuller(s,maxlag=10,autolag='AIC',regression='c')
                kp=kpss(s,regression='c',nlags='auto')
            lb=lambda v:acorr_ljungbox(v,lags=[5],return_df=True).lb_pvalue.iloc[0]
            a=dict(market=name,field=kind,n=len(s),adf=ad[0],adf_p=ad[1],adf_lag=ad[2],kpss=kp[0],kpss_p=kp[1],kpss_lag=kp[2])
            if kind=='change':
                a.update(lag1=s.autocorr(),abs_lag1=s.abs().autocorr(),lb5_p=lb(s),sq_lb5_p=lb(s*s),arch5_p=het_arch(s-s.mean(),nlags=5,ddof=1)[1],
                     skew=s.skew(),excess=s.kurt(),jb_p=jarque_bera(s).pvalue,levene_p=levene(*(subset(t,w).change.dropna() for w in periods[:3]),center='median').pvalue)
                # Centre the CUSUM of absolute moves. Scan one cut with 20 observations either side.
                f=(s.abs()-s.abs().mean()).cumsum()
                k=f.iloc[19:-20].abs().idxmax()
                a.update(split_after=t.loc[k,'date'],mean_left=s.loc[:k].abs().mean(),mean_right=s.loc[k+1:].abs().mean())
                for i,v in f.items():path.append([name,t.loc[i,'date'],v])
            rows.append(a)
    save('diagnostics',pd.DataFrame(rows))
    save('cusum',pd.DataFrame(path,columns=['market','date','cumulative_deviation']))
def markets():
    """Assemble the series on their respective observation calendars."""
    x={n:panel(n,s) for n,s in series()}
    save('panel',pd.concat(x.values(),ignore_index=True))
    summarise(x)
    diagnostics(x)
    pr=pairs(x)
    # Avoid reproducing restricted US index prices or returns. Import summary statistics only.
    if len(sys.argv)>1:
        raw=pd.read_csv(sys.argv[1]).set_index('observation_date').SP500.loc['2026':].dropna()
        assert list(raw.index)==read('spdates').date.tolist()
        x['SP500']=panel('SP500',raw)
        sp=pairs(x,True)
        sp.to_csv(D/'sp_aggregates.csv',index=False,float_format='%.12g')
        (D/'sp.sha256').write_text(hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()+'  SP500.csv\n')
    save('pairs',pd.concat([pr,read('sp_aggregates')],ignore_index=True))
    y=read('gpr')
    y['phase']=phase(y.date)
    save('risk',y.sort_values('GPRD',ascending=False))
    a=x['Brent'].merge(x['WTI'],on=['date','phase']).dropna(subset=['level_x','level_y'])
    a['spread']=a.level_x-a.level_y
    save('spread',a[['date','phase','spread']])
if __name__=='__main__':
    O.mkdir(exist_ok=True,parents=True)
    markets()
