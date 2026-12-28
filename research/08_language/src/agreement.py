"""Score independent blind CSVs without overwriting either reader's judgements."""
import sys
import pandas as pd
import numpy as np
from pathlib import Path
def score(folder,keyfile,out):
    """Measure blind agreement and export disagreements for adjudication."""
    key=pd.read_csv(keyfile,dtype={'id':str}).query("group=='Blind'").set_index('id')
    assert len(key)==60 and key.index.is_unique
    labels=['relevant','direction','language']
    allowed=[['yes','no','unsure'],['disruption','relief','both','unclear','na'],['positive','negative','neutral','mixed','unsure']]
    sheets=[]
    for reader in ['A','B']:
        s=pd.read_csv(Path(folder)/(reader+'_Blind.csv'),dtype=str,keep_default_na=False).set_index('id')
        assert s.index.is_unique and set(s.index)==set(key.index)
        assert s.group.eq('Blind').all() and s.reader.eq(reader).all()
        for k,v in zip(labels,allowed):assert s[k].isin(v).all(),f'Incomplete labels for {k}'
        assert s.direction.eq('na').equals(s.relevant.ne('yes'))
        sheets.append(s.loc[key.index])
    a,b=sheets;rows=[]
    for col in labels:
        aa,bb=a[col],b[col]
        if col=='direction':
            use=aa.ne('na')&bb.ne('na')
            aa=aa[use];bb=bb[use]
        agree=(aa==bb).mean()
        chance=aa.value_counts(normalize=True).mul(bb.value_counts(normalize=True),fill_value=0).sum()
        rows.append(dict(field=col,n=len(aa),agreement=agree,kappa=(agree-chance)/(1-chance) if chance<1 else np.nan,
                         counts_A=aa.value_counts().to_json(),counts_B=bb.value_counts().to_json()))
    out=Path(out);out.mkdir(exist_ok=False)
    pd.DataFrame(rows).to_csv(out/'agreement.csv',index=False)
    review=a[labels].add_suffix('_A').join(b[labels].add_suffix('_B'))
    review['disagreement']=a[labels].ne(b[labels]).any(axis=1)
    review.join(key[['supply_match','record']]).to_csv(out/'adjudication.csv')
if __name__=='__main__':score(*sys.argv[1:])
