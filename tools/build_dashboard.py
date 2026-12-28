"""Build a standalone local dashboard. No external requests or user tracking."""
from pathlib import Path
import json,sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
from geoscope import rows
tables='geopolitical brent benchmarks language delays primary destinations lags kenya weekly caps links states coverage'.split()
payload=json.dumps({k:rows(k) for k in tables},separators=(',',':'),allow_nan=False).replace('</','<\\/')
html=(root/'dashboard/template.html').read_text(encoding='utf-8').replace('/*TABLES*/',payload)
out=root/'dashboard/index.html'
if '--check' in sys.argv:
    if html!=out.read_text(encoding='utf-8'): raise SystemExit('Rebuild dashboard')
else: out.write_text(html,encoding='utf-8')
