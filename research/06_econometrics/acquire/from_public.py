"""Rebuild price inputs in a clean working copy using the dated ALFRED files."""
import hashlib
from pathlib import Path
import pandas as pd
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from vintages import fetch
from freeze import freeze

def prepare():
    """Assemble the input tables and verify the expected dates."""
    manifest=pd.read_csv('config/edition_hashes.csv')
    path=Path('input')
    if path.exists():raise FileExistsError('Use a fresh checkout with no input folder')
    with ThreadPoolExecutor(5) as pool:list(pool.map(fetch,manifest.vintage))
    for date,digest in manifest.itertuples(index=False):
        f=Path('tmp/vintages')/(date+'.csv')
        if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=digest:
            raise ValueError('Missing or changed source file '+date)
    path.mkdir()
    manifest[['vintage']].assign(series='DCOILBRENTEU').to_csv(path/'catalogue.csv',index=False)
    source=pd.read_csv('tmp/vintages/2026-12-23.csv',index_col=0,parse_dates=[0])
    b=source.iloc[:,0].reindex(pd.bdate_range('2015-01-02','2026-12-22')).rename('value')
    assert b.count()==3041 and b.dropna().gt(0).all()
    b.to_csv(path/'brent.csv',index_label='date',float_format='%.12g')
    t=pd.DataFrame({'date':b.index})
    t['end']=t.date.shift(-1)
    t['target']=100*(b.shift(-1)/b-1).abs().to_numpy()
    y=t.date.dt.year
    t['fold']=np.select([y<2024,y==2024,y==2025],['development','validation_24','validation_25'],default='case_26')
    t['purged']=t.fold.ne(t.fold.shift(-1)) & t.end.notna()
    t.loc[t.purged,'fold']='purged'
    t['target_ok']=t.target.notna()&~t.purged
    t['market']='Brent'
    t.to_csv(path/'targets.csv',index=False,float_format='%.12g')
    freeze()
if __name__=='__main__':prepare()
