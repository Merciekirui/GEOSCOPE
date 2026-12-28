"""Score GKG metadata after acquisition. Use the full argument for the six audit dates."""
from pathlib import Path as _Path
import sys as _sys
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "shared"))
import offline
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['RAYON_NUM_THREADS']='2'
import sys
from urllib.parse import parse_qsl,urlencode
def key(url):
 """Canonicalise a story URL so tracking parameters do not inflate article counts."""
 u=urlsplit(url)
 args=[(k,v) for k,v in parse_qsl(u.query,keep_blank_values=True) if not k.lower().startswith('utm_') and k.lower() not in ('fbclid','gclid')]
 return u.netloc.lower().removeprefix('www.')+u.path.rstrip('/')+'?'+urlencode(sorted(args))



from pathlib import Path
import json, re, hashlib
import numpy as np
import pandas as pd
from langid.langid import LanguageIdentifier,model
from urllib.parse import urlsplit
import onnxruntime as ort
ort.disable_telemetry_events()
from tokenizers import Tokenizer
PART=sys.argv[1]
assert PART in ['2022','2023','2024','2025','2026','full']
G=Path('full' if PART=='full' else 'gkg')
sys.path.insert(0,'../src')
from cues import markers
D=Path('../tmp')
D.mkdir(exist_ok=True)
for r in pd.read_csv('../input/model_hashes.csv').itertuples():
 assert hashlib.sha256((Path('raw')/r.file).read_bytes()).hexdigest()==r.sha256
def gather():
 """Read cached batch metadata and collect the candidate articles in time order."""
 batches=[]; stories=[]
 if PART=='full':
  from full import full_times
  index=full_times()
 else:
  plan=pd.read_csv('../config/calendar.csv',dtype={'batch':str})
  index=plan[plan.listed_1400 & plan.anchor.str.startswith(PART)].batch.tolist()
 for ts in sorted(index):
  p=G/(ts+'.json')
  assert p.exists(),ts
  g=json.loads(p.read_text())
  titles=g.pop('candidates')
  assert g['batch']==ts
  if g['status']!='ok':
   g['titles']=g['records']=None
  g['keywords']=len(titles) if g['status']=='ok' else None
  batches.append(g)
  for row in titles:stories.append([ts]+row)
 b=pd.DataFrame(batches)
 b['date']=pd.to_datetime(b.batch,format='%Y%m%d%H%M%S').dt.strftime('%Y-%m-%d')
 assert b.batch.is_unique and b.groupby('date').size().eq(96 if PART=='full' else 1).all()
 if PART=='full':assert b.status.eq('ok').all()
 b.to_csv('../input/'+PART+'_batches.csv',index=False)
 n=pd.DataFrame(stories,columns=['batch','record','source','title','url','document_tone','publisher_tag'])
 assert n.record.is_unique
 return n.sort_values(["batch","record"])
def screen():
 """Apply the language, topic and duplicate filters before scoring headlines."""
 n=gather()
 # A title match is only a candidate. Save rejected items as negative controls for review.
 words=r'\b(?:iran\w*|iraq\w*|war|wars|conflict|sanction\w*|supply|supplies|shipping|shipments?|tankers?|chokepoint|port|export\w*|pipeline\w*|hormuz|opec|russia\w*|ukrain\w*|attacks?|strikes?|blockade|gulf|middle east|strait|disruption\w*|ceasefire|outage\w*|embargo|red sea|saudi|output|production|invasion|refiner\w*|geopolitic\w*|libya|venezuela\w*)\b'
 other=r'\b(?:palm|olive|edible|sunflower|vegetable|soybean|canola|cooking|coconut|fish|essential|hair|castor|seed) oils?\b'
 n['supply_match']=n.title.str.contains(words,case=False)&~n.title.str.contains(other,case=False)
 n['title_key']=n.title.str.lower().str.replace(r'[^\w]+',' ',regex=True).str.strip().map(lambda s:hashlib.sha256(s.encode()).hexdigest())
 t=pd.to_datetime(n.batch,format='%Y%m%d%H%M%S',utc=True)
 pub=pd.to_datetime(n.publisher_tag,format='%Y%m%d%H%M%S',utc=True,errors='coerce')
 n['time_flag']=np.select([pub.isna(),pub>t],['missing or invalid','after batch'],default='not later, unverified')
 n['date']=t.dt.strftime('%Y-%m-%d')
 n['url_key']=n.url.map(key)
 n['repeat']=n.duplicated(['date','title_key'])|n.duplicated(['date','url_key'])
 li=LanguageIdentifier.from_modelstring(model,norm_probs=True)
 labels={t:li.classify(t) for t in n.title.unique()}
 n['lang']=[labels[t][0] for t in n.title]
 n['lang_conf']=[round(labels[t][1],6) for t in n.title]
 n.to_csv(D/(PART+'_headlines.csv'),index=False)
 # Score only screened English headlines once. Quantisation depends on batch shape, so fix the ordering.
 good=n[(n.lang=='en') & n.supply_match & ~n.repeat & (n.lang_conf>=.9)].sort_values('record')
 return good.copy()
def score():
 """Apply the language model to the screened records and write item scores."""
 good=screen()
 good=good.sort_values('record').reset_index(drop=True)
 print(len(good),flush=True)
 cfg=json.load(open('raw/hfcon'))
 assert cfg['id2label']=={'0':'positive','1':'negative','2':'neutral'}
 tokenizer=Tokenizer.from_file('raw/hftok')
 tokenizer.enable_truncation(max_length=128)
 tokenizer.enable_padding()
 opt=ort.SessionOptions()
 opt.intra_op_num_threads=3
 ses=ort.InferenceSession('raw/hfq',opt,providers=['CPUExecutionProvider'])
 probs=[]
 for _,day in good.groupby("date",sort=True):
  for i in range(0,len(day),16):
   tokens=tokenizer.encode_batch(day.title.iloc[i:i+16].tolist())
   inputs={k:np.array([getattr(t,v) for t in tokens],dtype=np.int64) for k,v in [('input_ids','ids'),('attention_mask','attention_mask'),('token_type_ids','type_ids')]}
   z=ses.run(None,inputs)[0].astype(float)
   a=np.exp(z-z.max(axis=1,keepdims=True))
   probs.extend(a/a.sum(axis=1,keepdims=True))
 result=pd.DataFrame(probs,columns=['positive','negative','neutral'])
 cols=['record','date','source','title_key','publisher_tag','document_tone']
 z=good[cols].copy()
 z['batch_utc']=pd.to_datetime(z.record.str.split('-').str[0],format='%Y%m%d%H%M%S',utc=True)
 z['tag_utc']=pd.to_datetime(z.publisher_tag,format='%Y%m%d%H%M%S',utc=True,errors='coerce')
 z['tag_check']=np.select([z.tag_utc.isna(),z.tag_utc>z.batch_utc],['missing','late'],default='ordered')
 z['url_hash']=good.url.map(key).map(lambda x:hashlib.sha256(x.encode()).hexdigest())
 z['published_verified_utc']=None
 z['historical_score_ready_utc']=None
 z=pd.concat([z,result],axis=1)
 z['signed']=z.positive-z.negative
 z=pd.concat([z,pd.DataFrame([markers(t) for t in good.title])],axis=1)
 z.to_csv('../input/'+PART+'_titles.csv',index=False)
 print('scored',len(z))
if __name__=="__main__":score()
