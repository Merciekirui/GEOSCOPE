from pathlib import Path
p=Path('build.py')
s=p.read_text()
s=s.replace(" n['ready_at_utc']=None", """ extra=source('additional_scores').set_index('record')
 assert extra.index.is_unique and set(extra.index)==set(n.loc[n.candidate&n.signed.isna(),'record'])
 assert np.allclose(extra.positive+extra.negative+extra.neutral,1) and np.allclose(extra.signed,extra.positive-extra.negative)
 n['rescored_for_day']=n.record.isin(extra.index)
 for col in ['positive','negative','neutral','signed']:
  n[col]=n[col].fillna(n.record.map(extra[col]))
 assert n[n.candidate].signed.notna().all()
 n['ready_at_utc']=None""")
s=s.replace(" put('global_quotes',wide,['date'])",""" put('global_quotes',wide,['date'])
 # Standardise the FX direction to currency units per USD, retaining provider-native levels separately.
 convention=h.drop_duplicates('series').set_index('series').country.str.startswith('*')
 fx=wide.set_index('date')[convention.index].dropna(how='all')
 assert fx.min().min()>0
 fx.loc[:,convention[convention].index]=1/fx.loc[:,convention[convention].index]
 tidy=fx.rename_axis(columns='series').stack(future_stack=True).rename('per_usd').reset_index()
 tidy['move_pct']=tidy.groupby('series').per_usd.pct_change(fill_method=None)*100
 put('fx_comparison',tidy,['series','date'])""")
s=s.replace(" db.executescript(\"\"\"\n CREATE VIEW production_history",''' # Select the latest published edition strictly before each calendar day. Preserve the age.
 rows=[]
 for date in pd.date_range('2026-01-01','2026-12-24').strftime('%Y-%m-%d'):
  past=dollar[dollar.issue<date].sort_values(['date','issue']).drop_duplicates('date',keep='last')
  if len(past)<2:continue
  a,z=past.iloc[-2],past.iloc[-1]
  rows.append([date,a.date,z.date,z.issue,z.as_published,abs(z.as_published/a.as_published-1)*100,(pd.Timestamp(date)-pd.Timestamp(z.date)).days])
 put('dollar_asof_day',pd.DataFrame(rows,columns=['day','previous','observed','issue','level','abs_move_pct','age_days']),['day'],True)
 db.executescript("""
 CREATE VIEW production_history''')
s=s.replace("if __name__=='__main__':main()",'''if __name__=='__main__':main()''')
p.write_text(s)
