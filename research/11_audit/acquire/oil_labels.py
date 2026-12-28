"""Score the CrudeOilNews gold split locally and retain only document counts and aggregate metrics."""
from pathlib import Path as _Path
import sys as _sys
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "shared"))
import offline
import hashlib,json
from pathlib import Path
import numpy as np,pandas as pd
from scipy.stats import spearmanr
import onnxruntime as ort
from tokenizers import Tokenizer
ort.disable_telemetry_events()
import sys,zipfile,re
from sklearn.metrics import average_precision_score,roc_auc_score
p=Path(sys.argv[1])
z=zipfile.ZipFile(p)
assert z.comment.decode()=='9fa4cfc51b00e985e53f909919a9d4907a11ca8b' and z.testzip() is None
records=[]
for f in sorted(z.namelist()):
    if '/Gold-standard/' not in f or not f.endswith('.json'):continue
    for r in json.loads(z.read(f)):
        tags=[e for e in r['golden-event-mentions'] if e['event_type'].lower()=='negative_sentiment']
        event=any(e['polarity'].lower()=='positive' and e['modality'].lower()=='asserted' for e in tags)
        sentence=' '.join(r['sentence'].split())
        records.append((hashlib.sha256(f.encode()).hexdigest(),sentence,sentence.casefold(),int(event) if event or not tags else -1))
raw=pd.DataFrame(records,columns=['doc','text','key','truth'])
x=raw[(raw.truth>=0)&(raw.groupby('key').truth.transform('nunique')==1)].drop_duplicates('key').set_index('text')
print('raw',len(raw),'retained',len(x),'events',x.truth.sum(),flush=True)
for r in pd.read_csv('../input/model_hashes.csv').itertuples():
    assert hashlib.sha256((Path('raw')/r.file).read_bytes()).hexdigest()==r.sha256
assert json.load(open('raw/hfcon'))['id2label']=={'0':'positive','1':'negative','2':'neutral'}
t=Tokenizer.from_file('raw/hftok')
t.enable_truncation(max_length=128);t.enable_padding()
opt=ort.SessionOptions();opt.intra_op_num_threads=3
ses=ort.InferenceSession('raw/hfq',opt,providers=['CPUExecutionProvider'])
pr=[]
for i in range(0,len(x),16):
    tok=t.encode_batch(list(x.index[i:i+16]))
    inp={k:np.array([getattr(u,v) for u in tok],dtype=np.int64) for k,v in [('input_ids','ids'),('attention_mask','attention_mask'),('token_type_ids','type_ids')]}
    z=ses.run(None,inp)[0].astype(float)
    a=np.exp(z-z.max(axis=1,keepdims=True))
    pr.extend(a/a.sum(1)[:,None])
pr=np.asarray(pr)
assert len(pr)==len(x) and np.allclose(pr.sum(1),1)
x['neg']=pr.argmax(1)==1
x['tag']=x.truth==1
x['tp']=x.neg&x.tag
x['fp']=x.neg&~x.tag
x['fn']=~x.neg&x.tag
x['tn']=~x.neg&~x.tag
x.groupby('doc')[['tp','fp','tn','fn']].sum().to_csv('../input/oil_counts.csv')
pd.DataFrame([dict(raw=len(raw),unique=len(x),tagged=x.truth.sum(),auc=roc_auc_score(x.truth,pr[:,1]),ap=average_precision_score(x.truth,pr[:,1]),sha256=hashlib.sha256(p.read_bytes()).hexdigest())]).to_csv('../input/oil_rank.csv',index=False)
print(x[['tp','fp','tn','fn']].sum())
