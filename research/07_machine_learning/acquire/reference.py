"""Generate the earlier baseline forecasts from the public price history."""
from pathlib import Path
from phase6 import load,walk
if __name__=='__main__':
    p=Path('input/forecasts.csv')
    if p.exists():raise FileExistsError(p)
    f,_=walk(*load())
    f.to_csv(p,index=False,float_format='%.12g')
