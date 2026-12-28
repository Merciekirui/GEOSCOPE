"""Reconcile non-forecast outputs and hold back unresolved evidence."""
import numpy as np,pandas as pd
from prices import read
from markets import load

def verify(out):
    """Validate the recorded outputs against the expected sample and arithmetic."""
    for phase in ['p9','p10']:
        e=read(phase+'_edges')
        keys=['panel','end','horizon'] if phase=='p9' else ['panel','spec','state','horizon']
        n=read(phase+'_network'+('s' if phase=='p10' else '')).set_index(keys)
        assert np.allclose(e.groupby(keys+['receiver']).share.sum(),100)
        external=e[e.source!=e.receiver]
        sums=external[external.source=='Brent'].groupby(keys).share.sum()
        incoming=external[external.receiver=='Brent'].groupby(keys).share.sum()
        assert np.allclose(n.loc[sums.index,'net'],sums-incoming)
        assert np.allclose(n.loc[sums.index,'outward'],sums)
        assert np.allclose(n.loc[incoming.index,'inward'],incoming)
        assert len(n)==len(sums)
        print(phase,len(n),'network matrices checked')
    r=read('p10_week_states').query("sample=='case'")
    assert len(r)==51 and r.high.sum()==33 and (r.high==(r.probability>=.5)).all()
    rr=load(None)['USDKES']['abs'].dropna()
    prior=rr.rolling(22).median()
    z=read('p10_kes_diagnostic',parse_dates=['anchor','end'])
    assert np.allclose(z['median'],prior.reindex(z.anchor-pd.Timedelta(days=1),method='ffill'))
    s=read('p10_kes_summary')
    for row in s.itertuples():
        g=z[z.end.dt.year==row.year]
        a=abs(g.y-g[row.comparison]).mean();b=abs(g.y-g.full).mean()
        assert np.allclose([len(g),a,b,100*(1-b/a)],[row.n,row.comparison_mae,row.full_mae,row.gain_pct])
    # Check whether the strongest apparent gain is concentrated in just one period.
    y=read('p10_predictions',parse_dates=['anchor','end']).query("market=='USDKES'").set_index('anchor')
    v=z.set_index('anchor').join(y[['additive','hybrid']])
    assert np.allclose(v.full,v.hybrid)
    rows=[]
    for k,t in v.groupby(v.end.dt.to_period('Q')):
        rows.append([k,len(t),*[abs(t.y-t[m]).mean() for m in ['median','additive','full','own','no_tone','no_oil']]])
    pd.DataFrame(rows,columns='quarter n median ridge full own no_tone no_oil'.split()).to_csv(out/'kes_quarters.csv',index=False)
    roll=read('p10_predictions',parse_dates=['end']).query("market=='Brent'")
    one=pd.read_csv(out/'news_replay.csv',parse_dates=['end']).query('lag==0').set_index('end')
    assert np.allclose(roll.base,one.loc[roll.end,'base']) and np.allclose(roll.additive,one.loc[roll.end,'tone_model'])
    # Confirm that score rows do not treat absent files as genuinely quiet news.
    g=read('nlp8_issues')
    assert g.loc[g.status!='ok',['quiet','tone','hits']].isna().all().all()
    assert g.loc[g.quiet.eq(1),'tone'].isna().all()
    assert not set(g.loc[g.status!='ok','anchor'])&set(read('p10_schedule').anchor)
    print('Shilling, Markov labels and quiet/gap distinctions checked.')
def oil(out):
    """Compare language labels with external oil event annotations."""
    q=read('oil_counts')
    assert q.doc.is_unique
    x=q[['tp','fp','tn','fn']].to_numpy()
    rng=np.random.default_rng(2026)
    samples=x[rng.integers(len(x),size=(5000,len(x)))].sum(1)
    tp,fp,tn,fn=np.vstack([x.sum(0),samples]).T
    r=read('oil_rank').iloc[0]
    assert tp[0]+fn[0]==r.tagged and x.sum()==r['unique']
    rows=[]
    for name,m in [('prevalence',(tp+fn)/(tp+fn+tn+fp)),('precision',tp/(tp+fp)),('recall',tp/(tp+fn)),('F1',2*tp/(2*tp+fp+fn))]:
        rows.append([name,m[0],*np.quantile(m[1:],[.025,.975])])
    pd.DataFrame(rows,columns='measure estimate low high'.split()).to_csv(out/'oil_audit.csv',index=False)
    key=read('review_key',dtype={'id':str})
    assert key.id.is_unique and key.record.is_unique and key.group.value_counts().to_dict()=={'Blind':60,'Pilot':40}
    for col in ['title_key','url_hash']:
        assert not set(key[key.group=='Blind'][col])&set(key[key.group=='Pilot'][col])
    print('Reviewed pilot and blind identifiers. No human responses scored by this script.')
