"""Convert an authorised private audit snapshot to fixed, non-daily summaries."""
from pathlib import Path
import hashlib
import argparse
import pandas as pd
import numpy as np

def export(base, dest):
    """Validate the source manifest and write the selected aggregate tables."""
    for item in (base/'inputs.sha256').read_text().splitlines():
        digest, f = item.split('  ')
        if hashlib.sha256((base/f).read_bytes()).hexdigest()!=digest:
            raise ValueError(f'Input mismatch in {f}')
    dest.mkdir(exist_ok=False)
    def get(name,source='input'):
        """Read the named observations from the relevant input or results files."""
        return pd.read_csv(base/source/(name+'.csv'))
    def save(name,frame,cols):
        """Write the named results table to the output directory."""
        frame[cols.split()].to_csv(dest/(name+'.csv'),index=False,float_format='%.11g',lineterminator='\n')
    r=get('recalculated','results')
    r=r[r.period.isin(['2024','2025','2026']) & r.clock.isin(['ML','archive'])]
    assert r.groupby(['model','period']).MAE.std().fillna(0).max()<1e-8
    save('benchmarks',r.drop_duplicates(['period','model']).sort_values(['period','model']),'period model n MAE RMSE QLIKE')
    g=get('stability','results')
    save('sensitivity',g[g['sample'].isin(['all','omit_March','omit_peak','omit_max','Q1','Q2','Q3','Q4'])],'year sample model n MAE RMSE')
    save('months',get('months','results').query("year==2026 and model=='XGBoost'"),'month n total_gain')
    save('delays',get('delays','results'),'year delay n baseline tone gain_pct')
    save('primary',get('primary','results'),'market hypothesis block n low other enough gain lo hi p protocol joint')
    d=get('p9_scores').query("year==2026 and way=='forward' and spec=='main'")
    save('destinations',d,'market n first last baseline extended gain_pct')
    save('lags',get('destination_delays','results'),'market extra_weekdays n gain_pct omit_march_pct')
    save('kenya',get('kes_quarters','results'),'quarter n median ridge full own no_tone no_oil')
    save('secondary',get('secondary','results'),'market model block n estimate lo hi p across_18')
    w=get('p9_network').query("panel in ['Six','Five']")
    save('weekly',w,'panel end horizon total outward inward net')
    edges=get('p9_edges')
    save('links',edges[(edges.panel=='Six')&edges.end.isin(['2026-02-27','2026-03-27','2026-06-26'])],'end horizon source receiver share')
    a=get('p10_networks').query("panel=='Core'")
    save('states',a,'spec state pairs first last horizon net')
    save('oil_check',get('oil_audit','results'),'measure estimate low high')
    pred=get('nlp8_predictions').query("method=='ridge' and delay==0")
    errors=pred[['price','volume','document','headline']].sub(pred.target,axis=0).abs()
    data=errors.groupby(pred.end.str[:4]).mean()
    data['n']=pred.groupby(pred.end.str[:4]).size()
    data['covered']=pred.quiet.eq(0).groupby(pred.end.str[:4]).sum()
    save('language',data.rename_axis('year').reset_index(),'year n covered price volume document headline')
    paths=get('price_paths','results').query("end >= '2026-01-01'")
    x=paths.groupby(paths.end.str[:7]).target.agg(['size','mean','median','sum'])
    save('brent',x.rename_axis('month').reset_index(),'month size mean median sum')
    days=get('archive','results')
    days['usable']=days.files.eq(96)&days.hits.notna()
    x=days.groupby(days.date.str[:4]).agg(dates=('date','size'),readable=('usable','sum'),items=('hits','sum'),verified=('strict_ok','sum'))
    save('coverage',x.rename_axis('year').reset_index(),'year dates readable items verified')
    # The two sets of tests retain separate reference families.
    b=get('bench_dm').query("clock=='archive' and period=='2026' and loss=='MAE' and lags==10")
    m=get('ml_dm').query("reference=='Median22' and period=='2026' and metric=='MAE' and lags==10")
    save('comparison',pd.concat([b.assign(family='bench'),m.assign(family='ML')]),'family model n DM p holm')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot',type=Path)
    parser.add_argument('new_folder',type=Path)
    args=parser.parse_args()
    export(args.snapshot,args.new_folder)
