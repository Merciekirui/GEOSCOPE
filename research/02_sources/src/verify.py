"""Regression checks for the 24 December snapshot. Run after audit.py."""
from audit import *
assert (len(fx),len(comp),len(exclude))==(2987,195,2)
assert (comp.gap.abs()<.005001).sum()==194
assert len(wide.NASI.dropna())==186 and len(wide.USDKES.dropna())==195
assert (grid.six_present.sum(),grid.strict_ready.sum())==(177,0)
assert not len(idx.symmetric_difference(cal))
assert h.differs.sum()==19 and h.issue.nunique()==52
assert len(s['DCOILBRENTEU'])==3041
assert len(s['Forexite'])==252
assert (u.loc['20260302',['records','hits','late_tags']].tolist()==[121024,1513,9])
assert g.listed.sum()==408014
assert len(reg)==22 and reg.notna().all().all()
assert all((ROOT/p).is_file() for p in reg.location)
print('All frozen-snapshot checks passed.')
