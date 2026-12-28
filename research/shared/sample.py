"""Acquire a fixed UTC cross-section, recording failed attempts separately from zero matches."""
from datetime import date,timedelta
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit,unquote
from zipfile import ZipFile
from io import BytesIO
import hashlib,subprocess,html,json,re,sys
D=Path('gkg')
D.mkdir(exist_ok=True)
def parse(ts):
 """Fetch one GDELT batch and distinguish a failed download from an empty screen."""
 url='https://data.gdeltproject.org/gdeltv2/'+ts+'.gkg.csv.zip'
 p=D/(ts+'.json')
 if p.exists() and json.loads(p.read_text())['status']=='ok':return
 out={'batch':ts,'source':url,'status':'failed','records':0,'titles':0,'candidates':[]}
 try:
  r=subprocess.run(['curl','-fsSL','--max-time','50',url],capture_output=True,check=True)
  out['sha256']=hashlib.sha256(r.stdout).hexdigest()
  with ZipFile(BytesIO(r.stdout)) as z:
   assert len(z.namelist())==1 and z.namelist()[0].startswith(ts)
   for b in re.split(rb"\n(?="+ts.encode()+rb"-[0-9]+\t)",z.read(z.namelist()[0])):
    a=b.rstrip(b'\n\r').split(b'\t')
    assert len(a)>=27 and a[1].decode()==ts
    out['records']+=1
    title=re.search(b'<PAGE_TITLE>(.*?)</PAGE_TITLE>',a[26])
    if not title:continue
    txt=' '.join(html.unescape(title[1].decode('utf8','replace')).split())
    if not txt:continue
    out['titles']+=1
    if not re.search(r'\b(oil|brent|crude|petroleum|opec|wti)\b',txt,re.I):continue
    tag=re.search(b'<PAGE_PRECISEPUBTIMESTAMP>([0-9]{14})<',a[26])
    out['candidates'].append([a[0].decode(),a[3].decode('utf8','replace'),txt,a[4].decode('utf8','replace'),float(a[15].split(b',')[0]),tag[1].decode() if tag else ''])
  out['status']='ok'
 except Exception as e:
  out['status']=type(e).__name__+str(getattr(e,'returncode',''))
  out['candidates']=[]
 p.write_text(json.dumps(out))
 print(ts,out['status'],out['records'],out['titles'],len(out['candidates']),flush=True)
