"""Assemble only the public research outputs in a fresh, isolated web root."""
from pathlib import Path
import shutil
import sys
root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]).resolve()
if out.exists() and any(out.iterdir()):
    raise SystemExit('Choose a new or empty folder')
out.mkdir(parents=True, exist_ok=True)
page = (root / 'dashboard/index.html').read_text(encoding='utf-8')
for name in ('brief.pdf', 'paper.pdf'):
    assert f'../docs/{name}' in page
    shutil.copyfile(root / 'docs' / name, out / name)
(out/'index.html').write_text(page.replace('../docs/', './'),encoding='utf-8')
