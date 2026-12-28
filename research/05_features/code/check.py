from build import *
from tempfile import TemporaryDirectory
def unit():
    """Check the calculations on small examples that need no provider data."""
    d=pd.bdate_range('2023-11-01',periods=88,name='date')
    p=pd.Series(100+np.sin(np.arange(len(d))),index=d)
    x,q=own(p)
    assert x.abs22.iloc[:23].isna().all() and pd.notna(x.abs22.iloc[23])
    np.testing.assert_allclose(x.rv22,x.up22+x.down22,atol=1e-10)
    assert q.purged.sum()==1 and not q.loc[q.purged,'target_ok'].any()
    p2=p.copy()
    p2.iloc[40:]*=1.8
    x2,q2=own(p2)
    pd.testing.assert_frame_equal(x.iloc[:41],x2.iloc[:41])
    assert q.target.iloc[39]!=q2.target.iloc[39]
    base=pairs({'Brent':p,'WTI':p*1.4,'US10Y':p,'JPY':p,'ZAR':p,'INR':p,'EUR':p})
    changed=pairs({'Brent':p2,'WTI':p2*1.4,'US10Y':p2,'JPY':p2,'ZAR':p2,'INR':p2,'EUR':p2})
    pd.testing.assert_frame_equal(base.iloc[:41],changed.iloc[:41])
    p2.iloc[30:32]=[np.nan,-33]
    f,_=own(p2)
    assert f.abs1.iloc[31:34].isna().all()
    r=pd.DataFrame({'key':d[::5]})
    assert prior(d,r,'key').key.iloc[5]==d[0]
    at=pd.Timestamp('2026-02-26T12:00Z')
    a=at-pd.Timedelta('2h')
    b=at-pd.Timedelta('1h')
    z=pd.DataFrame([[a,b,b],[a,b,None],[a,b,at],[a,b,at+pd.Timedelta('1s')],[b,a,b]],columns=['published','arrived','scored'])
    assert select_known(z,at).tolist()==[True,False,False,False,False]
    print('Passed timing, embargo, future perturbation, sign, gap and variance checks.')
def check():
    """Check the calculated results against independent identities or reference fits."""
    with TemporaryDirectory() as tmp:
        out=Path(tmp)/'run'
        build(out)
        actual=sorted(f.name for f in out.glob('*.csv'))
        assert actual==sorted(f.name for f in (ROOT/'results').glob('*.csv'))
        for n in actual:
            x=pd.read_csv(out/n,low_memory=False)
            pd.testing.assert_frame_equal(x,pd.read_csv(ROOT/'results'/n,low_memory=False),rtol=1e-7,atol=1e-9)
        M=pd.read_csv(out/'brent_features.csv')
        assert not {'target','end','target_ok','purged','next_abs_move'}.intersection(M)
        for k in ['oil_observed_through','pair_observed_through','edition_vintage','news_utc_day','context_issue','context_usd_issue']:
            assert (M[k].isna()|pd.to_datetime(M[k]).lt(pd.to_datetime(M.date))).all()
        r=M[M.date=='2026-03-05'].iloc[0]
        assert r.edition_last_day=='2026-03-02' and r.edition_last_price==77.24
        assert np.isclose(r.edition_released_abs1,100*(77.24/71.32-1))
        assert M.loc[M.date.eq('2026-03-04'),'edition_vintage'].item()=='2026-02-25'
        N=pd.read_csv(out/'news_days.csv')
        assert not N.strict_ok.any() and N.files.eq(96).all()
        assert N.loc[N.date.eq('2026-03-11'),'volume_surprise3'].isna().all()
        assert N.loc[N.date.eq('2026-03-02'),'hits'].item()==805
        assert pd.read_csv(out/'calendar.csv').fit_allowed.sum()==0
        tested=pd.read_csv(out/'price_visibility.csv').query("date>='2026-01-01'")
        assert len(tested)==248 and tested.delay_days.median()==6 and tested.different.sum()==0
        assert N.hits.sum()==6415 and N.records.sum()==2931273
        assert len(M)==3123
        assert not (M.filter(regex='^(oil|pair|news|context|edition)_').select_dtypes('number').abs()>1e10).any().any()
        print('Rebuilt and compared',len(actual),'tables. Spot checks passed.')
if __name__=='__main__':
    unit()
    if '--unit' not in sys.argv:check()
