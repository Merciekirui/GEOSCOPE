"""Audit a bounded, deterministic sample of public metadata. Do not keep article bodies."""
import sys,json,hashlib,re,subprocess,html
from pathlib import Path
from urllib.parse import urlsplit
import pandas as pd
from bs4 import BeautifulSoup
from difflib import SequenceMatcher
from concurrent.futures import ThreadPoolExecutor
HOSTS=['oilprice.com','arabnews.com','hellenicshippingnews.com','aljazeera.com','rigzone.com','offshore-technology.com']
def normal(s):
    """Reduce a title to lower-case tokens for comparison with publisher metadata."""
    return ' '.join(re.findall('[a-z0-9]+',html.unescape(s.lower())))
def time_utc(s):
    """Parse an explicitly zoned publication time and flag ambiguous timestamps as missing."""
    if not s or not re.search(r'(?:Z|[+-]\d\d:?\d\d)$',s.strip()):return pd.NaT
    return pd.to_datetime(s,errors='coerce',utc=True)
def fetch(row):
    """Check a publisher page for timing evidence linked to the original article."""
    a=dict(record=row.record,source=row.source,batch_utc=row.batch_utc,tag_utc=row.tag_utc,
        status='unavailable',checksum='',similarity=None,published=None,modified=None,
        ordered_metadata=False,history_verified=False,tag_same_minute=None)
    u=urlsplit(row.url)
    if u.scheme!='https' or u.netloc not in [row.source,'www.'+row.source]:return a
    result=subprocess.run(['curl','--max-time','25','--max-filesize','4500000','-fsS',row.url],capture_output=True)
    if result.returncode!=0:
        a['status']='curl_'+str(result.returncode);return a
    a['checksum']=hashlib.sha256(result.stdout).hexdigest()
    soup=BeautifulSoup(result.stdout.decode('utf8','replace'),'html.parser')
    meta={str(m.get('property') or m.get('name')).lower():str(m.get('content','')) for m in soup.select('meta[content]')}
    texts=[meta.get('og:title','')]+[n.get_text(' ',strip=True) for n in soup.select('title, h1')[:4]]
    pub=[meta.get(k,'') for k in ['article:published_time','datepublished','pubdate','date']]
    modified=[meta.get('article:modified_time','')]
    def inspect(obj):
        """Walk nested publisher metadata to find article records and publication dates."""
        if isinstance(obj,list):
            for item in obj:inspect(item)
        if isinstance(obj,dict):
            if '@graph' in obj:inspect(obj['@graph'])
            if 'article' in str(obj.get('@type','')).lower():
                texts.append(str(obj.get('headline','')))
                pub.append(str(obj.get('datePublished','')))
                modified.append(str(obj.get('dateModified','')))
    for block in soup.select('script[type="application/ld+json"]'):
        try:inspect(json.loads(block.get_text()))
        except (ValueError,TypeError):pass
    score=max(SequenceMatcher(None,normal(row.title),normal(t)).ratio() for t in texts)
    a['similarity']=round(score,4)
    if score<.85:a['status']='title_mismatch';return a
    dates=set(t for t in map(time_utc,pub) if not pd.isna(t))
    mods=[t for t in map(time_utc,modified) if not pd.isna(t)]
    if mods:a['modified']=max(mods).isoformat()
    if len(dates)!=1:a['status']='no_zoned_time' if not dates else 'conflict';return a
    dt=next(iter(dates))
    a['published']=dt.isoformat()
    a['ordered_metadata']=dt<=pd.Timestamp(row.batch_utc)
    a['status']='ordered' if a['ordered_metadata'] else 'published_later'
    if pd.notna(row.tag_utc):a['tag_same_minute']=dt.floor('min')==pd.Timestamp(row.tag_utc).floor('min')
    return a
if __name__=='__main__':
    for y in sys.argv[1:]:
        n=pd.read_csv('input/'+y+'_titles.csv')
        x=pd.read_csv('tmp/'+y+'_headlines.csv')
        d=n[n.source.isin(HOSTS)].merge(x[['record','url','title']],on='record',validate='one_to_one')
        d=d.sort_values('title_key').groupby('source').head(4)
        with ThreadPoolExecutor(5) as pool:rows=list(pool.map(fetch,d.itertuples()))
        a=pd.DataFrame(rows);a.to_csv('input/'+y+'_publication.csv',index=False)
        print(y,len(a),a.status.value_counts().to_dict(),flush=True)
