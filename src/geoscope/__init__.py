"""Offline analysis of GEOSCOPE aggregate tables. Uses only the standard library."""
from pathlib import Path
import csv
from math import isclose

ROOT = Path(__file__).resolve().parents[2]

def scalar(x):
    """Parse a CSV value while preserving missing entries and text labels."""
    if x == '': return None
    if x in ('True','False'): return x == 'True'
    try: return int(x)
    except ValueError:
        try: return float(x)
        except ValueError: return x

def rows(table, **filters):
    """Read public observations, preserving missing estimates as None."""
    if not table.isidentifier(): raise ValueError(table)
    with (ROOT / 'data' / (table + '.csv')).open(encoding='utf-8', newline='') as f:
        records = [{k:scalar(v) for k,v in r.items()} for r in csv.DictReader(f)]
    return [r for r in records if all(r[k]==v for k,v in filters.items())]

def gain(reference, alternative):
    """Return the percentage reduction in error, with negative values indicating deterioration."""
    if reference <= 0: raise ValueError('A positive reference error is required')
    return 100*(1-alternative/reference)

def weighted(records, field, weight='n'):
    """Average the selected measure using the number of observations or a supplied weight."""
    return sum(r[field]*r[weight] for r in records)/sum(r[weight] for r in records)

def rank(year=2026, metric='MAE'):
    """Order the price models by the selected annual loss, lowest first."""
    if metric not in ('MAE','RMSE','QLIKE'): raise ValueError(metric)
    return sorted(rows('benchmarks', period=year),key=lambda r:r[metric])

def flow(end='2026-03-27', horizon=4):
    """Row-normalised shares have a receiver in each row and source in each column."""
    z=rows('links',end=end,horizon=horizon)
    if len(z)!=36: raise ValueError('Select a six-market milestone and a valid horizon')
    return sum(r['share']*((r['source']=='Brent')-(r['receiver']=='Brent')) for r in z)

def holm(p):
    """Adjust a family of probabilities by Holm’s step-down procedure in the original order."""
    order=sorted(range(len(p)),key=p.__getitem__)
    last=0
    adjusted=[None]*len(p)
    for j,i in enumerate(order):
        last=max(last,min(1,(len(p)-j)*p[i]))
        adjusted[i]=last
    return adjusted

def summary():
    """Reconstruct the headline comparisons from the published aggregate tables."""
    from statistics import mean
    weekly=rows('weekly',panel='Six',horizon=4)
    b=rows('brent')
    news=rows('language',year=2026)[0]
    kes=[x for x in rows('kenya') if x['quarter'].startswith('2026')]
    return {'before_March':weighted(b[:2],'mean','size'),'March':b[2]['mean'],
            'after_March':weighted(b[3:],'mean','size'),
            'document_gain_pct':gain(news['volume'],news['document']),
            'headline_gain_pct':gain(news['volume'],news['headline']),
            'net_Jan_Feb_Friday_mean':mean(r['net'] for r in weekly if r['end']<'2026-03'),
            'net_March_Friday_mean':mean(r['net'] for r in weekly if r['end'].startswith('2026-03')),
            'net_27_March':flow(),
            'net_27_March_cap95':rows('caps',end='2026-03-27',quantile=.95)[0]['net'],
            'net_27_March_cap99':rows('caps',end='2026-03-27',quantile=.99)[0]['net'],
            'shilling_hybrid_gain_vs_median_pct':
            gain(weighted(kes,'median'),weighted(kes,'full'))}
