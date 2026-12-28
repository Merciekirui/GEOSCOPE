"""Generate the earlier baseline forecasts from the public price history."""
from pathlib import Path as _Path
import sys as _sys
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "06_econometrics/src"))
from pathlib import Path
from model import load,walk
if __name__=='__main__':
    p=Path('input/forecasts.csv')
    if p.exists():raise FileExistsError(p)
    f,_=walk(*load())
    f.to_csv(p,index=False,float_format='%.12g')
