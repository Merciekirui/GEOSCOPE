"""Dated agency articles. Topic and context flags are screening aids, with no sentiment claim."""
import re,hashlib,pandas as pd
from pathlib import Path
from bs4 import BeautifulSoup
from urllib.parse import urljoin
def archive():
    """Read the dated article archive for the coverage audit."""
    rows=[];log=[]
    for year in range(2015,2026):
        path=Path('tmp/eia')/str(year)
        url=path.with_suffix('.url').read_text()
        soup=BeautifulSoup(path.read_text(encoding='utf-8'),'html.parser')
        n=0
        for el in soup.select('span.date'):
            d=pd.to_datetime(el.get_text(strip=True),format='%B %d, %Y')
            link=el.find_parent('li').select_one('h2 a')
            assert link and d.year==year
            title=' '.join(link.get_text(' ',strip=True).split())
            article=urljoin(url,link['href'])
            code=re.search(r'[?&]id=(\d+)',article)
            assert code,(title,article)
            oil=bool(re.search(r'\b(oil|crude|petroleum|brent|wti|opec|refiner\w*)\b',title,re.I))
            context=bool(re.search(r'\b(conflict|sanctions?|war|strait|hormuz|suez|opec|russia\w*|ukrain\w*|iran\w*|iraq\w*|saudi|venezuela\w*|disrupt\w*|embargo|chokepoint\w*|red sea|libya\w*|middle east|gulf|pipeline\w*|attack\w*|outage\w*)\b',title,re.I))
            rows.append([d.date(),code[1],article,title,oil,oil and context])
            n+=1
        assert n>100
        log.append([year,url,n,hashlib.sha256(path.read_bytes()).hexdigest()])
    a=pd.DataFrame(rows,columns=['date','id','url','title','oil','oil_context']).sort_values(['date','id'])
    print('Repeated IDs',a.id.duplicated().sum())
    a.drop_duplicates('id').to_csv('input/eia_archive.csv',index=False)
    pd.DataFrame(log,columns=['year','url','rows','sha256']).to_csv('input/eia_sources.csv',index=False)
    print(a.groupby(a.date.astype(str).str[:4]).agg(articles=('id','size'),oil=('oil','sum'),context=('oil_context','sum')))
if __name__=='__main__':archive()
