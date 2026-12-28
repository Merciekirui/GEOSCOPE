"""Score a fixed financial-headline test split locally and retain summary metrics only."""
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
p=Path('../tmp/test.csv')
d=pd.read_csv(p)
d=d[d.format=='headline'].copy()
# Average conflicting target labels where one headline occurs more than once.
x=d.groupby('sentence',sort=False).sentiment_score.mean()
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
pr=np.asarray(pr);s=pr[:,0]-pr[:,1];y=x.to_numpy()
rng=np.random.default_rng(2026)
idx=rng.integers(len(y),size=(5000,len(y)))
from scipy.stats import rankdata
def centre(a):
    """Centre and scale within-row ranks for the correlation calculation."""
    u=rankdata(a,axis=1);u-=u.mean(axis=1)[:,None]
    return u/np.linalg.norm(u,axis=1)[:,None]
lo,hi=np.percentile((centre(s[idx])*centre(y[idx])).sum(1),[2.5,97.5])
m=y!=0
a=dict(rows=len(d),headlines=len(x),nonzero=int(m.sum()),positive=int((y>0).sum()),negative=int((y<0).sum()),neutral_model=int((pr.argmax(1)==2).sum()),sign_correct=int((s[m]*y[m]>0).sum()),rho=spearmanr(s,y).statistic,lo=lo,hi=hi,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
pd.DataFrame([a]).to_csv('../input/external.csv',index=False)
print(a)
