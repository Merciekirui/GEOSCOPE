"""Print vector figures with Chromium. Check controls on both desktop and phone layouts."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import sys,shutil
dest=Path(sys.argv[1] if len(sys.argv)>1 else 'output').resolve()
with sync_playwright() as pw:
    import os
    opts={'executable_path':os.environ['CHROME']} if 'CHROME' in os.environ else {}
    b=pw.chromium.launch(**opts)
    pg=b.new_page(viewport={'width':1260,'height':860})
    errors=[]
    pg.on('pageerror',lambda exc:errors.append(str(exc)))
    pg.goto((dest/'GEOSCOPE_EDA_Dashboard.html').as_uri())
    assert not errors,errors
    for k in ('Before','Shock','Later','All'):
        pg.select_option('#period',k)
        for j in ('pearson','absolute','spearman'):
            pg.select_option('#mode',j)
            assert 'NaN' not in pg.inner_text('#heat') and pg.locator('#heat td').count()==121
    pg.select_option('#period','Shock')
    assert '5.43%' in pg.inner_text('#kpi')
    for k in ('change','abs_move','level'):pg.select_option('#measure',k)
    for k in ('ZAR','USDKES','NASI'):pg.select_option('#other',k)
    for k in ('per10k','mean','date'):pg.select_option('#sort',k)
    pg.locator('#oilchart svg').click()
    assert 'Brent' in pg.inner_text('#oilread')
    assert not errors,errors
    pg.reload()
    pg.evaluate('window.scrollTo(0,0)')
    if Path('tmp').exists():pg.screenshot(path='tmp/screen.png')
    pg.set_viewport_size({'width':390,'height':844})
    assert pg.evaluate('document.body.scrollWidth<=390')
    if Path('tmp').exists():pg.screenshot(path='tmp/mobile.png')
    pg.set_viewport_size({'width':1260,'height':860})
    pg.emulate_media(media='print')
    checks=pg.evaluate("""[...document.querySelectorAll('.sheet')].map(x=>[x.querySelector('footer').getBoundingClientRect().top-x.querySelector('footer').previousElementSibling.getBoundingClientRect().bottom,x.scrollWidth-x.clientWidth])""")
    print('Clearance and horizontal overflow',checks)
    pg.pdf(path=str(dest/'GEOSCOPE_EDA_Report.pdf'),format='A4',print_background=True,prefer_css_page_size=True)
    assert len(checks)==5 and all(gap>5 and over<=1 for gap,over in checks)
    b.close()
