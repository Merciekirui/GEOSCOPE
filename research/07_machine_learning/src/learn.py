"""Financial models, fitted on expanding training sets. No use of the case-year scores."""
import os
for name in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:os.environ[name]='1'
import numpy as np
import pandas as pd
import torch
from torch import nn
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression, Ridge,Lasso,ElasticNet
from sklearn.svm import SVR
from sklearn.ensemble import ExtraTreesRegressor,RandomForestRegressor
from catboost import CatBoostRegressor,Pool
from lightgbm import LGBMRegressor
from xgboost import XGBRegressor
from panel import FEATURES,SEQ
torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)
SEED=2026
GRID={'OLS':[0],'Ridge':[1,100],'Lasso':[.002,.02],'ElasticNet':[.002,.02],
    'SVR':[.25,1],'RandomForest':[10,40],'ExtraTrees':[10,40],'XGBoost':[2,4],
    'LightGBM':[2,4],'CatBoost':[2,4],'LSTM':[6],'GRU':[6]}

def learner(m,p):
    """Construct a regression model with the specified hyperparameters."""
    if m=='OLS':return LinearRegression()
    if m=='Ridge':return Ridge(alpha=p)
    if m=='Lasso':return Lasso(alpha=p,max_iter=20000)
    if m=='ElasticNet':return ElasticNet(alpha=p,l1_ratio=.5,max_iter=20000)
    if m=='SVR':return SVR(C=p,epsilon=.1,gamma='scale')
    if m in ('RandomForest','ExtraTrees'):
        cls=RandomForestRegressor if m=='RandomForest' else ExtraTreesRegressor
        return cls(n_estimators=60,min_samples_leaf=p,max_features=.7,n_jobs=1,random_state=SEED)
    if m=='XGBoost':
        return XGBRegressor(max_depth=p,n_estimators=65,learning_rate=.05,min_child_weight=10,
                            tree_method='hist',n_jobs=1,random_state=SEED)
    if m=='LightGBM':
        return LGBMRegressor(n_estimators=65,max_depth=p,num_leaves=2**p,learning_rate=.05,
            min_child_samples=20,verbosity=-1,n_jobs=1,random_state=SEED,deterministic=True,force_col_wise=True)
    if m=='CatBoost':
        return CatBoostRegressor(iterations=65,depth=p,learning_rate=.05,random_seed=SEED,
            verbose=False,thread_count=1,allow_writing_files=False)
    raise ValueError(m)

def recurrent(m,p,t,u,y):
    """Train the sequence model on past returns and predict the held-out observations."""
    # A small model limits parameter count when many adjacent anchors share a price history.
    torch.manual_seed(SEED)
    seq=np.vstack([t[SEQ].values,u[SEQ].values])
    x=np.stack([np.arcsinh(seq),np.log1p(abs(seq))],axis=2)
    x=torch.tensor(x,dtype=torch.float32)
    age=StandardScaler().fit(t[['age','horizon']])
    a=torch.tensor(age.transform(pd.concat([t,u])[['age','horizon']]),dtype=torch.float32)
    target=torch.tensor(y,dtype=torch.float32)
    block=(nn.GRU if m=='GRU' else nn.LSTM)(2,p,batch_first=True)
    head=nn.Linear(p+2,1)
    params=[*block.parameters(),*head.parameters()]
    optim=torch.optim.Adam(params,lr=.015)
    def output(i):
        """Read the final recurrent state for the selected sequences and convert it into predictions."""
        final=block(x[i])[0][:,-1,:]
        return head(torch.cat((final,a[i]),dim=1)).flatten()
    for ep in range(8):
        for ix in torch.randperm(len(t)).split(128):
            optim.zero_grad()
            loss=nn.functional.mse_loss(output(ix),target[ix])
            loss.backward()
            nn.utils.clip_grad_norm_(params,1.)
            optim.step()
    with torch.no_grad():
        return output(slice(len(t),None)).numpy().astype(float)

def fit_month(t,u,grid):
    """Fit candidate learners on the current monthly training sample and predict the next block."""
    y=np.log1p(t.y.to_numpy())
    scale=StandardScaler().fit(t[FEATURES])
    X=pd.DataFrame(scale.transform(t[FEATURES]),columns=FEATURES)
    Z=pd.DataFrame(scale.transform(u[FEATURES]),columns=FEATURES)
    preds={};shap={}
    for m,values in grid.items():
        for p in values:
            if m in ('GRU','LSTM'):
                mu=recurrent(m,p,t,u,y)
            else:
                model=learner(m,p).fit(X,y)
                mu=model.predict(Z)
                if m=='CatBoost':
                    phi=model.get_feature_importance(Pool(Z),type='ShapValues',thread_count=1)
                    assert np.allclose(phi.sum(axis=1),mu,atol=1e-8)
                    shap[p]=pd.DataFrame(phi,index=u.index,columns=FEATURES+['base_log'])
                    shap[p]['pred_log']=mu
            pred=np.maximum(0,np.expm1(mu))
            assert np.isfinite(pred).all()
            preds[(m,p)]=pred
    return preds,shap
