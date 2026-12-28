import numpy as np
import pandas as pd
from scipy.stats import norm
PANELS={'Six':'Brent SP500 NASI USDKES US10Y Gold','Five':'Brent SP500 USDKES US10Y Gold',
        'FX':'Brent USDKES US10Y ZAR INR EUR JPY WTI','Nairobi':'Brent NASI USDKES US10Y',
        'ExGold':'Brent SP500 NASI USDKES US10Y'}
def holm(p):
    """Adjust a family of probabilities by Holm’s step-down procedure in the original order."""
    p=np.asarray(p)
    order=p.argsort()
    return np.maximum.accumulate(p[order]*np.arange(len(p),0,-1)).clip(0,1)[order.argsort()]
def fit(z):
    """Fit a standardised one-lag VAR and reject deficient or unstable windows."""
    z=(z-z.mean(0))/z.std(0)
    X=np.column_stack([np.ones(len(z)-1),z[:-1]])
    B,_,rank,_=np.linalg.lstsq(X,z[1:],rcond=None)
    if rank!=X.shape[1]:raise ValueError('rank')
    u=z[1:]-X@B
    A=B[1:].T
    radius=max(abs(np.linalg.eigvals(A)))
    if radius>=1:raise ValueError('unstable')
    S=u.T@u/(len(X)-len(B))
    if np.linalg.eigvalsh(S).min()<=1e-12:raise ValueError('singular covariance')
    return A,S,X,u,radius
def shares(A,S,h):
    """Compute row-normalised forecast variance shares with receivers in rows and sources in columns."""
    # The common forecast variance denominator cancels when each receiving row sums to 100.
    power=np.eye(len(S));num=np.zeros_like(S,dtype=float)
    for _ in range(h):
        num+=(power@S)**2/np.diag(S)
        power=power@A
    return 100*num/num.sum(1)[:,None]
def lagtests(A,X,u,names):
    """Test each lagged link using autocorrelation-adjusted errors and correct for multiple tests."""
    # Conditional Granger non-predictability, one lag. Bartlett HAC with four lags.
    inv=np.linalg.inv(X.T@X)
    tests=[]
    for i,r in enumerate(names):
        f=X*u[:,i,None]
        v=f.T@f
        for lag in range(1,5):
            g=f[lag:].T@f[:-lag]
            v+=(1-lag/5)*(g+g.T)
        se=np.sqrt(np.diag(inv@v@inv)*len(X)/(len(X)-X.shape[1]))[1:]
        for j,s in enumerate(names):
            if i!=j:
                tests.append([s,r,A[i,j],se[j],2*norm.sf(abs(A[i,j]/se[j]))])
    return [row+[p] for row,p in zip(tests,holm([t[-1] for t in tests]))]
def run(W,C,out):
    """Refit each Friday window and export shares, lag tests and capped comparisons."""
    stats=[];edges=[];audit=[];tests=[];stress=[]
    for name,nodes in PANELS.items():
        n=nodes.split()
        if not set(n)<=set(W):continue
        for date in W.loc['2026':].index:
            window=W.loc[:date,n].tail(104)
            c=C.loc[window.index,n]
            reason='ok'
            if len(window)!=104 or window.isna().any().any():reason='incomplete'
            elif (window.std()==0).any():reason='constant'
            else:
                try:A,S,X,u,radius=fit(window.to_numpy())
                except ValueError as e:reason=str(e)
            audit.append([name,date,window.index.min(),reason,int(c.lt(2).sum().sum()),int(window.isna().sum().sum()),radius if reason=='ok' else None])
            if reason!='ok':continue
            for h in (1,4,8):
                m=shares(A,S,h)
                assert np.allclose(m.sum(1),100) and (m>=0).all()
                outward=m[1:,0].sum();inward=m[0,1:].sum()
                stats.append([name,date,h,(m.sum()-m.trace())/len(n),outward,inward,outward-inward])
                edges.extend([name,date,h,s,r,m[i,j]] for i,r in enumerate(n) for j,s in enumerate(n))
            if date.strftime('%m%d') in ['0227','0327','0626','1218']:
                tests.extend([name,date]+row for row in lagtests(A,X,u,n))
                # Cap each series inside each window. Dates and spacing stay fixed.
                for q in [.95,.99]:
                    cap=window.clip(upper=window.quantile(q),axis=1)
                    try:
                        a,s,*_=fit(cap.to_numpy())
                        d=shares(a,s,4)
                        stress.append([name,date,q,d[1:,0].sum(),d[0,1:].sum(),d[1:,0].sum()-d[0,1:].sum(),'ok'])
                    except ValueError as e:stress.append([name,date,q,None,None,None,str(e)])
    for key,rows,cols in [('network',stats,'panel end horizon total outward inward net'),('edges',edges,'panel end horizon source receiver share'),('windows',audit,'panel end first status thin_cells missing_cells radius'),('lags',tests,'panel end source receiver coefficient se p holm'),('caps',stress,'panel end quantile outward inward net status')]:
        pd.DataFrame(rows,columns=cols.split()).to_csv(out/(key+'.csv'),index=False)
