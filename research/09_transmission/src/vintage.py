"""Build the point-in-time dataset. Outcomes from later editions never generate a signal."""
from pathlib import Path
import numpy as np
import pandas as pd
from functools import lru_cache

class Archive:
    """Reconstruct the historical price series as it appeared in each dated release."""
    def __init__(self,path='input'):
        """Load recorded prices, edition dates and changes for later point-in-time queries."""
        path=Path(path)
        self.p=pd.read_csv(path/'brent.csv',index_col=0,parse_dates=[0]).value
        self.e=pd.read_csv(path/'editions.csv',index_col=0,parse_dates=[0,1])
        ch=pd.read_csv(path/'changes.csv',parse_dates=['vintage','date'])
        self.ch={k:g.set_index('date').replacement for k,g in ch.groupby('vintage')}
        assert self.e.index.is_unique and self.e.index.is_monotonic_increasing
        assert self.p.index.equals(pd.bdate_range(*self.p.index[[0,-1]]))
        assert (self.e.last_quote<=self.e.index).all()
    def prior(self,d):
        """Locate the most recent eligible edition before the requested date."""
        j=self.e.index.searchsorted(d)-1
        if j<0:raise ValueError('No earlier edition')
        return self.e.index[j]
    @lru_cache(None)
    def snapshot(self,v):
        """Reconstruct the price history for the selected release."""
        row=self.e.loc[v]
        px=self.p.loc[:row.last_quote].copy()
        if v in self.ch:
            delta=self.ch[v]
            assert delta.index.isin(px.index).all()
            px.loc[delta.index]=delta.to_numpy()
        assert px.count()==row.quotes and px.dropna().gt(0).all()
        return px,100*px.pct_change(fill_method=None)
