"""Pack only derived weekly statistics, grouped contrasts and aggregate scores."""
import sys,json
import pandas as pd
from pathlib import Path
p=Path(sys.argv[1])
def get(name):
    """Read the named observations from the relevant input or results files."""
    return pd.read_csv(p/(name+'.csv'))
tables={'k':get('kes_summary').query('year==2026 and block==5'),'w':get('week_states').query("sample=='case'"),
        'n':get('networks').query("status=='ok'"),'e':get('edges').query("source=='Brent' and receiver!='Brent'"),
        'c':get('inference').query("model=='increment' and block==5 and test=='contrast'"),
        's':get('scores').query("omit=='none'")}
data={k:json.loads(d.to_json(orient='records')) for k,d in tables.items()}
Path(sys.argv[2]).write_text(Path('src/explorer.html').read_text(encoding='utf8').replace('__DATA__',json.dumps(data,separators=(',',':'))),encoding='utf8')
