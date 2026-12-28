"""Run the 36 expanding windows. Select on 2024/25 and save settings before forecasting 2026."""
from learn import GRID, fit_month
from panel import Archive,reference,match,FEATURES
import numpy as np
import pandas as pd
import json,sys
from pathlib import Path

def save(frame,file,index=True):
    """Write the named results table to the output directory."""
    frame.to_csv(file,float_format='%.12g',index=index)

def run(out):
    """Execute the experiment and write its results to the requested directory."""
    out=Path(out)
    out.mkdir(parents=True,exist_ok=False)
    db=Archive()
    z=db.build()
    a=reference()
    match(db,z,a)
    save(z,out/'design.csv')
    fitlog=[]
    paths=[];explain=[]
    for stage in ('validation','case'):
        pairs=a[a.end.dt.year<2026] if stage=='validation' else a[a.end.dt.year==2026]
        grid=GRID if stage=='validation' else {m:[p] for m,p in settings.items()}
        estimates=[];phis={p:[] for p in grid['CatBoost']}
        for period,rows in pairs.groupby(pairs.index.to_period('M')):
            ref=pd.offsets.BDay().rollforward(period.start_time)
            t,v=db.training(z,ref)
            assert rows.fit_vintage.eq(v).all() and rows.fit_date.eq(ref).all()
            assert t.end.max()<=rows.fit_end.min()<ref<=rows.index.min()
            u=z.loc[rows.index]
            forecasts,contributions=fit_month(t,u,grid)
            estimates.append(pd.DataFrame(forecasts,index=u.index))
            for p,frame in contributions.items():phis[p].append(frame)
            fitlog.append(dict(stage=stage,refit=ref,edition=v,train_start=t.index.min(),train_last_end=t.end.max(),
                    n_train=len(t),eval_first=u.index.min(),eval_last=u.index.max(),n_eval=len(u),
                    specifications=len(forecasts)))
            print(stage,period,len(t),len(u),flush=True)
        daily=pd.concat(estimates)
        if stage=='validation':
            assert daily.index.max().year==2025 and len(daily)==495
            loss=daily.sub(pairs.target,axis=0).abs()
            means=loss.mean()
            settings={m:min(GRID[m],key=lambda p:means[m,p]) for m in GRID}
            chosen=min(GRID,key=lambda m:means[m,settings[m]])
            tuning=pd.DataFrame([dict(model=m,setting=p,MAE_2024=loss.loc['2024',(m,p)].mean(),
                    MAE_2025=loss.loc['2025',(m,p)].mean(),validation_MAE=means[m,p],selected=settings[m]==p)
                    for m,p in means.index])
            save(tuning,out/'tuning.csv',False)
            valid=daily.copy()
            valid.columns=[f'{m}_{p}' for m,p in daily.columns]
            save(valid,out/'validation_paths.csv')
            lock={'selected':settings,'leading_learner':chosen,'last_validation_anchor':str(daily.index.max().date())}
            (out/'selection.json').write_text(json.dumps(lock,indent=2))
            print('Locked settings',lock,flush=True)
        paths.append(pd.DataFrame({m:daily[m,settings[m]] for m in GRID}))
        explain.extend(phis[settings['CatBoost']])
    base=['date','end','fit_date','fit_vintage','fit_end','vintage','last','age','horizon','full22',
          'target','Median22','ARCH','GARCH','HAR','EWMA','Median22_v','ARCH_v','GARCH_v','HAR_v','EWMA_v']
    f=a[base[1:]].join(pd.concat(paths),validate='one_to_one')
    f['Hybrid']=.5*(f[chosen]+f.GARCH)
    assert len(f)==738 and f.notna().all().all()
    save(f,out/'predictions.csv')
    save(pd.DataFrame(fitlog),out/'fits.csv',False)
    h=pd.concat(explain)
    assert h.index.equals(f.index) and np.allclose(np.maximum(0,np.expm1(h.pred_log)),f.CatBoost)
    save(h,out/'catboost_shap.csv')
    sh=[]
    for label,part in [('validation',h.loc[:'2025']),('case',h.loc['2026']),('March',h.loc['2026-03'])]:
        vals=part[FEATURES].abs().mean().sort_values(ascending=False)
        for key,v in vals.items():
            sh.append(dict(period=label,feature=key,mean_abs=v,share=v/vals.sum(),mean_signed=part[key].mean()))
    save(pd.DataFrame(sh),out/'importance.csv',False)
    from evaluation import evaluate
    evaluate(out)

if __name__=='__main__':run(sys.argv[1])
