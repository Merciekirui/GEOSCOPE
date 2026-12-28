from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess
def get(year):
    """Read the named observations from the relevant input or results files."""
    url=f'https://www.eia.gov/todayinenergy/archive.php?my={year}'
    p=Path('tmp/eia')/str(year)
    p.parent.mkdir(parents=True,exist_ok=True)
    if p.is_file():return
    raw=subprocess.run(['curl','-fsSL','--max-time','35',url],capture_output=True)
    if raw.returncode==0:
        p.write_bytes(raw.stdout)
        p.with_suffix('.url').write_text(url)
    print(year,raw.returncode,len(raw.stdout),flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(4) as ex:list(ex.map(get,range(2015,2026)))
