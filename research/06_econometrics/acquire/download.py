from sample import parse,ThreadPoolExecutor
from pathlib import Path
import csv
def times():
    with open('../input/days.csv') as f:
        dates=[r['date'].replace('-','') for r in csv.DictReader(f)]
    return [f'{d}{h:02}{m:02}00' for d in dates[::-1] for h in range(24) for m in range(0,60,15)]
if __name__=='__main__':
    with ThreadPoolExecutor(12) as pool:list(pool.map(parse,times()))
