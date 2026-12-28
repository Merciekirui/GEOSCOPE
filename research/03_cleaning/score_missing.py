"""Optional local regeneration of the within-day candidates missing earlier model scores."""
from pathlib import Path as _Path
import sys as _sys
_sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "shared"))
import offline
import os,sys
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['RAYON_NUM_THREADS']='2'
import onnxruntime as ort
ort.disable_telemetry_events()
from tokenizers import Tokenizer
import sqlite3,json
import pandas as pd,numpy as np
from pathlib import Path
from build import ROOT,sha
def score(database,raw):
 """Apply the language model to the screened records and write item scores."""
 hashes=pd.read_csv(ROOT/'inputs_model.csv').set_index('file').sha256
 for k in ('hfq','hfcon','hftok'):assert sha(raw/k)==hashes[k]
 with sqlite3.connect(database) as con:
  good=pd.read_sql("SELECT record,title FROM headlines WHERE candidate=1 AND signed IS NULL ORDER BY record",con)
 cfg=json.load(open(raw/'hfcon'))
 assert cfg['id2label']=={'0':'positive','1':'negative','2':'neutral'}
 tok=Tokenizer.from_file(str(raw/'hftok'))
 tok.enable_truncation(max_length=128)
 tok.enable_padding()
 opt=ort.SessionOptions()
 opt.intra_op_num_threads=3
 ses=ort.InferenceSession(str(raw/'hfq'),opt,providers=['CPUExecutionProvider'])
 probs=[]
 for i in range(0,len(good),16):
  tokens=tok.encode_batch(good.title.iloc[i:i+16].tolist())
  batch={k:np.array([getattr(t,v) for t in tokens],dtype=np.int64) for k,v in [('input_ids','ids'),('attention_mask','attention_mask'),('token_type_ids','type_ids')]}
  z=ses.run(None,batch)[0].astype(float)
  a=np.exp(z-z.max(axis=1,keepdims=True))
  probs.extend(a/a.sum(axis=1,keepdims=True))
 result=pd.DataFrame(probs,columns=['positive','negative','neutral'])
 result.insert(0,'record',good.record.values)
 result['signed']=result.positive-result.negative
 return result
if __name__=='__main__':
 result=score(sys.argv[1],Path(sys.argv[2]))
 print(len(result))
 result.to_csv(sys.argv[3],index=False,mode='x')
