"""Build the offline explorer and print layout from frozen aggregate tables."""
from pathlib import Path
import pandas as pd
import json,sys
def build(dest):
    """Render the exploratory results into a local HTML view."""
    dest=Path(dest)
    dest.mkdir(exist_ok=True,parents=True)
    src=Path(__file__).with_name('explorer.html').read_text()
    for key in ['news','pairs','panel','rolling','windows','risk','diagnostics','event','spread']:
        df=pd.read_csv('results/'+key+'.csv')
        if key=='panel':df=df[['market','date','phase','level','change','abs_move']]
        if key=='rolling':df=df[~df.market.str.contains('_')]
        src=src.replace('@'+key+'@',df.to_json(orient='records',double_precision=7).replace('<','\\u003c'))
    (dest/'GEOSCOPE_EDA_Dashboard.html').write_text(src)
if __name__=='__main__':build(sys.argv[1] if len(sys.argv)>1 else 'output')
