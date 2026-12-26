"""Verify the public release without downloading any prices or third-party data."""
import csv
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT=Path(__file__).resolve().parents[1]

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':
            self.paths.append(dict(attrs)['href'])

class Release(unittest.TestCase):
    def test_staging(self):
        with TemporaryDirectory() as temp:
            folder=Path(temp)/'site'
            cmd=[sys.executable,str(ROOT/'tools/stage_site.py'),str(folder)]
            subprocess.run(cmd,check=True)
            self.assertEqual({p.name for p in folder.iterdir()},{'index.html','paper.pdf','brief.pdf'})
            links=Links()
            links.feed((folder/'index.html').read_text(encoding='utf-8'))
            self.assertEqual(set(links.paths),{'./paper.pdf','./brief.pdf'})
            for item in links.paths:
                self.assertEqual((folder/item).read_bytes(),(ROOT/'docs'/item).read_bytes())
            self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)

    def test_static_dashboard(self):
        subprocess.run([sys.executable,str(ROOT/'tools/build_dashboard.py'),'--check'],check=True)
        doc=(ROOT/'dashboard/index.html').read_text(encoding='utf-8')
        self.assertNotIn('/*TABLES*/',doc)
        self.assertNotIn('<script src=',doc)
        l=Links()
        l.feed(doc)
        for href in l.paths:
            self.assertTrue((ROOT/'dashboard'/href).is_file())

    def test_screen(self):
        with (ROOT/'data/geopolitical.csv').open() as f:
            test=[r for r in csv.DictReader(f) if r['year']=='2026']
        self.assertEqual({r['added'] for r in test},{'headline','document'})
        for r in test:
            self.assertEqual((r['n'],r['covered']),('243','165'))
            self.assertAlmostEqual(100*(1-float(r['extended'])/float(r['baseline'])),float(r['gain_pct']))
            self.assertLess(float(r['low']),0)
            self.assertGreater(float(r['high']),0)
