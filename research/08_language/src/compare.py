"""Compare a saved and regenerated study, with tolerances for different numerical libraries."""
import pandas as pd
from pathlib import Path
import sys
def compare(a,b):
    """Check corresponding records from two inputs for discrepancies."""
    paths=sorted(Path(a).glob('*.csv'))
    assert len(paths)==15 and {p.name for p in paths}=={p.name for p in Path(b).glob('*.csv')}
    for p in paths:
        q=Path(b)/p.name
        pd.testing.assert_frame_equal(pd.read_csv(p),pd.read_csv(q),check_exact=False,atol=1e-8,rtol=1e-6)
        print(p.name,'identical' if p.read_bytes()==q.read_bytes() else 'within tolerance')
if __name__=='__main__':compare(*sys.argv[1:])
