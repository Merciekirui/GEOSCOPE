"""Assess availability and external validity independently from forecast loss."""
from pathlib import Path
from archive import YEARS,get
import pandas as pd
import numpy as np
import sys
def audit(out):
    """Summarise publication evidence and coverage of the news sample."""
    out=Path(out)
    pub=get(YEARS,'publication')
    n=get(YEARS,'titles')
    assert pub.record.is_unique and set(pub.record)<=set(n.record) and not pub.history_verified.any()
    for f in ['published','modified','batch_utc','tag_utc']:
        pub[f]=pd.to_datetime(pub[f],utc=True,format='mixed')
    pub['later_edit']=pub.modified.gt(pub.batch_utc)
    assert pub.ordered_metadata.eq(pub.published.le(pub.batch_utc)).all()
    assert pub.loc[pub.ordered_metadata,'similarity'].min()>=.85
    pub.to_csv(out/'metadata.csv',index=False)
    ordered=pub[pub.ordered_metadata]
    print('metadata',pub.status.value_counts().to_dict(),'matching tag minute',ordered.tag_same_minute.eq(True).sum(),'later edits',ordered.later_edit.sum())
    i=pd.read_csv(out/'issues.csv')
    h=i.groupby(i.anchor.str[:4]).agg(scheduled=('anchor','size'),observed=('hits','count'),matches=('hits','sum'),
       quiet=('quiet','sum'),median_count=('hits','median'),geopolitical=('geopolitical','sum'),threat=('threat_cue','sum'),
       act=('action_cue','sum'),pressure=('supply_pressure','sum'),relief=('relief_cue','sum'),mixed=('mixed_cue','sum'),
       negative=('negatives','sum'),mean_tone=('tone','mean'),mean_finbert=('finbert','mean'))
    h.to_csv(out/'annual.csv',index_label='year')
    print(h.to_string())
    z=pd.read_csv(out/'issue_vs_day.csv')
    print('overlap finite days',z[['tone_day','tone_issue']].dropna().shape,z.finbert_issue.corr(z.finbert_day),z.tone_issue.corr(z.tone_day))
    print('sources',n.source.nunique(),'most common',n.source.value_counts().head(3).to_dict())
    ex=pd.read_csv('input/external_counts.csv')
    assert ex.document_hash.is_unique
    assert ex[['tp','fp','tn','fn']].sum(axis=1).eq(ex.sentences).all()
    tp,fp,tn,fn=ex[['tp','fp','tn','fn']].sum()
    summary={'files':len(ex),'sentences':ex.sentences.sum(),'tp':tp,'fp':fp,'tn':tn,'fn':fn,
             'precision':tp/(tp+fp),'recall':tp/(tp+fn),'f1':2*tp/(2*tp+fp+fn)}
    print('External',summary)
    pd.DataFrame([summary]).to_csv(out/'external.csv',index=False)
    d=pd.read_csv(out/'complete_days.csv')
    assert not d.strict_ok.any() and not i.strict_ok.any()
    gates=[]
    for year in [2024,2025,2026]:
        k=d[(d.date<str(year))&d.hits.notna()]
        gates.append(dict(start_year=year,full_utc_days=len(k),verified_windows=int(k.strict_ok.sum()),
             minimum_news=100,minimum_pairs=252,strict_test='blocked'))
    pd.DataFrame(gates).to_csv(out/'strict_gate.csv',index=False)
if __name__=='__main__':audit(sys.argv[1])
