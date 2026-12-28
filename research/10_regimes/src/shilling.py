"""Post-result diagnostic to separate nonlinear fitting from the information added."""
from daily import *
def check_shilling(data,out):
    """Recalculate the shilling forecasts and compare them with the archived paths."""
    news=pd.read_csv('input/issues.csv',parse_dates=['anchor','date']).set_index('anchor')
    c,oil=signals(news,Archive())
    r=data['USDKES']['abs']
    own=history(r)
    own['median']=r.dropna().rolling(22).median()
    x=c.join(own.reindex(c.index-pd.Timedelta(days=1),method='ffill').set_axis(c.index))
    x['add']=oil.latest
    labels=data['USDKES'].rename_axis('date').reset_index().dropna().set_index('start')
    x['end']=labels.date;x['y']=labels['abs']
    x=x[(news.status=='ok')&~((x.index.year!=x.end.dt.year)&(x.index.year>=2023))].dropna()
    prior=pd.read_csv(out/'predictions.csv',parse_dates=['anchor','fit']).query("market=='USDKES'").set_index('anchor')
    rows=[]
    for ref,g in prior.groupby('fit'):
        tr=x[x.end<ref-pd.Timedelta(days=7)]
        te=x.loc[g.index].copy()
        assert np.allclose(te.y,g.y) and (te.observed<te.index).all()
        assert np.allclose(ridge(tr,te,BASE+['add']),g.additive)
        for name,cols in [('own',BASE[:3]),('no_oil',BASE),('no_tone',[j for j in BASE if j!='tone']+['add'])]:
            te[name]=hybrid(tr,te,cols)
        te['full']=g.hybrid
        rows.append(te[['end','y','median','own','no_oil','no_tone','full']])
    z=pd.concat(rows)
    z.to_csv(out/'kes_diagnostic.csv')
    summary=[]
    for year,g in z.groupby(z.end.dt.year):
        for col in ['median','own','no_tone','no_oil']:
            r=abs(g.y-g[col]);e=abs(g.y-g.full)
            for block in [5,10]:
                gain=(r-e).to_numpy()
                mask=np.ones(len(g),bool)
                boot=bootstrap(gain,mask,mask,block)[:,0]
                lo,hi=np.quantile(boot,[.025,.975])
                summary.append([year,col,block,len(g),r.mean(),e.mean(),100*(1-e.mean()/r.mean()),gain.mean(),lo,hi])
    pd.DataFrame(summary,columns='year comparison block n comparison_mae full_mae gain_pct gain lo hi'.split()).to_csv(out/'kes_summary.csv',index=False)
