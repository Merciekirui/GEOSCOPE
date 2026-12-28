"""Recreate the selected XGBoost paths and reconcile native SHAP contributions."""
import json,sys
from pathlib import Path
from learn import learner
from panel import Archive,FEATURES,reference
from sklearn.preprocessing import StandardScaler
import numpy as np
import pandas as pd
from xgboost import DMatrix

def explain(out):
    """Estimate how the fitted price model responds to its input features."""
    out=Path(out)
    lock=json.loads((out/'selection.json').read_text())
    db=Archive()
    z=db.build()
    f=pd.read_csv(out/'predictions.csv',index_col=0,parse_dates=['date','fit_date'])
    blocks=[]
    for ref,rows in f.groupby('fit_date'):
        t,_=db.training(z,ref)
        sc=StandardScaler().fit(t[FEATURES])
        X=pd.DataFrame(sc.transform(t[FEATURES]),columns=FEATURES)
        Z=pd.DataFrame(sc.transform(z.loc[rows.index,FEATURES]),columns=FEATURES)
        m=learner('XGBoost',lock['selected']['XGBoost']).fit(X,np.log1p(t.y.to_numpy()))
        mu=m.predict(Z)
        assert np.allclose(rows.XGBoost,np.maximum(0,np.expm1(mu)),atol=1e-6)
        phi=m.get_booster().predict(DMatrix(Z,nthread=1),pred_contribs=True)
        assert np.allclose(phi.sum(1),mu,atol=2e-6)
        block=pd.DataFrame(phi,index=rows.index,columns=FEATURES+['base_log'])
        block['pred_log']=mu
        blocks.append(block)
    h=pd.concat(blocks)
    h.to_csv(out/'xgboost_shap.csv',float_format='%.12g')
    data=[]
    for period,u in [('validation',h.loc[:'2025']),('case',h.loc['2026']),('March',h.loc['2026-03'])]:
        vals=u[FEATURES].abs().mean().sort_values(ascending=False)
        for k,x in vals.items():data.append(dict(period=period,feature=k,mean_abs=x,share=x/vals.sum(),mean_signed=u[k].mean()))
    pd.DataFrame(data).to_csv(out/'xgboost_importance.csv',index=False,float_format='%.12g')
    print('XGBoost predictions and contributions reconciled',len(h))
if __name__=='__main__':explain(sys.argv[1])
