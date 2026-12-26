"""Render an editable HTML manuscript to a paginated PDF using local Chrome."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import sys,os
with sync_playwright() as play:
    b=play.chromium.launch(executable_path=os.getenv('CHROME') or None,args=['--disable-gpu'])
    for src in sys.argv[1:]:
        page=b.new_page()
        path=Path(src).resolve()
        page.goto(path.as_uri())
        page.emulate_media(media='print')
        page.evaluate('document.fonts.ready')
        assert page.evaluate('Array.from(document.images).every(i=>i.complete && i.naturalWidth>0)')
        gaps=page.evaluate('''() => Array.from(document.querySelectorAll('section')).map((s,i)=>{
        const ft=document.createElement('footer');
        ft.innerHTML='<span>GEOSCOPE &nbsp; / &nbsp; Mercy Chepkorir</span><span>'+String(i+1).padStart(2,'0')+' &nbsp; / &nbsp; '+document.querySelectorAll('section').length+'</span>';
        s.appendChild(ft);
        return Math.floor(ft.getBoundingClientRect().top-ft.previousElementSibling.getBoundingClientRect().bottom)})''')
        print(src,gaps)
        page.pdf(path=str(path.with_suffix('.pdf')),print_background=True,prefer_css_page_size=True,tagged=True)
        page.close()
    b.close()
