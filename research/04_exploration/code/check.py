"""Synthetic tests work with no proprietary files. Private checks also rebuild all outputs."""
import csv,statistics,math,tempfile,sys,hashlib,subprocess,os
from pathlib import Path
import pandas as pd
from research import panel,phase
def unit():
    """Check the calculations on small examples that need no provider data."""
    dates=['2026-02-27','2026-03-02','2026-03-03','2026-03-04']
    t=panel('Test',pd.Series([80,88,None,92],index=dates))
    assert math.isclose(t.change[1],10) and t.change.isna().sum()==3
    assert list(phase(pd.Series(['2026-02-27','2026-02-28','2026-03-31','2026-04-01'])))==['Before','Shock','Shock','Later']
    z=panel('US10Y',pd.Series([4.20,4.27],index=dates[:2]))
    assert math.isclose(z.change[1],7)
    print('Passed boundary, gap, percentage and basis point checks')
def verify():
    """Validate the recorded outputs against the expected sample and arithmetic."""
    for line in Path('inputs.sha256').read_text().splitlines():
        dig,name=line.split('  ',1)
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==dig,name
    with tempfile.TemporaryDirectory() as tmp:
        for cmd in ['research','text_analysis']:
            subprocess.run([sys.executable,'code/'+cmd+'.py'],check=True,env={**os.environ,'RESULTS':tmp},stdout=subprocess.DEVNULL)
        paths=sorted(Path('results').glob('*.csv'))
        assert len(paths)==len(list(Path(tmp).glob('*.csv')))==13
        for p in paths:
            a,b=pd.read_csv(p),pd.read_csv(Path(tmp)/p.name)
            pd.testing.assert_frame_equal(a,b,rtol=1e-7,atol=1e-9)
        print('Reproduced',len(paths),'result tables')
    # Cross-check key calculations without using pandas percentage changes or correlation.
    with open('data/market.csv') as handle:
        series={}
        for r in csv.DictReader(handle):
            if r['feed'] in ['EIA','KenyaStocks','Frankfurter_CBK']:
                series.setdefault(r['feed'],{})[r['date']]=float(r['screened_value']) if r['screened_value'] else None
    def get(k):
        """Read the named observations from the relevant input or results files."""
        rows=list(series[k].items())
        return {(s,d):100*(b-a)/a for (s,a),(d,b) in zip(rows,rows[1:]) if a and b and d<='2026-03-31'}
    br=get('EIA')
    pre=[b for k,b in br.items() if k[1]<'2026-02-28']
    during={k:b for k,b in br.items() if k[1]>='2026-02-28'}
    assert len(pre)==40 and len(during)==22
    assert round(statistics.mean(map(abs,pre)),2)==1.73 and round(statistics.mean(map(abs,during.values())),2)==5.43
    for feed,target in [('KenyaStocks',.32577615),('Frankfurter_CBK',-.068086)]:
        q=get(feed)
        dates=sorted(q.keys()&during.keys())
        assert len(dates)==20 and abs(statistics.correlation([br[d] for d in dates],[q[d] for d in dates])-target)<1e-6
    n=pd.read_csv('results/news.csv')
    assert len(n)==14 and n.iloc[1:].hits.sum()==5349 and n.iloc[1:].records.sum()==1585639
    assert n.positive.add(n.neutral).add(n.negative).eq(n.hits).all()
    h=pd.read_csv('results/reconcile_USDKES.csv').set_index('date')
    assert h.loc['2026-08-13','exclude'] and h.exclude.sum()==4
    print('Passed independent oil, Kenya and news checks')
if __name__=='__main__':
    unit()
    if '--unit' not in sys.argv:verify()
