"""Parse the first numerical field in CBK exchange-rate and market indicator tables. Reject ambiguous rows."""
from pathlib import Path
import hashlib,sys,subprocess,re
import pandas as pd
rows=[]
for p in sorted(Path(sys.argv[1]).glob('Weekly-CBK-Bulletin-*.pdf')):
 if not p.read_bytes().startswith(b'%PDF'):continue
 text=subprocess.check_output(['pdftotext','-layout',str(p),'-']).decode()
 issue=pd.Timestamp(p.stem.split('Bulletin-')[1].replace('-',' '))
 print(p.name,' '.join(text.split())[:35])
 for series,heading in [('USDKES','Kenya Shilling Exchange Rates'),('NASI','Performance of Key Market Indicators')]:
  m=re.search(r'Table\s+(\d+)\s*:\s*'+heading,text,re.I)
  assert m
  i=int(m[1])
  t=re.split(r'Table\s+\d+\s*:|\f',text[m.end():])[0]
  vals=re.findall(r'^\s*(\d{1,2}-[A-Za-z]{3}-26)\s+(\d{3}\.\d{2})\s',t,re.M)
  print(series,len(vals),vals[:1],vals[-1:], ' '.join(t.split())[:55])
  for dt,x in vals:
   d=pd.to_datetime(dt,format='%d-%b-%y')
   assert 0<=(issue-d).days<20 and d.weekday()<5 and (120<float(x)<140 if series=="USDKES" else 150<float(x)<300)
   rows.append([str(d.date()),series,float(x),str(issue.date()),'https://centralbank.go.ke/wp-content/uploads/documents/'+p.name,i,hashlib.sha256(p.read_bytes()).hexdigest()])
df=pd.DataFrame(rows,columns=['date','series','value','issue','url','table','sha256'])
assert not df.duplicated(['issue','series','date']).any()
df.sort_values(['issue','date','series']).to_csv(sys.argv[2],index=False)
