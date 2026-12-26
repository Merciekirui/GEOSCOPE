"""Fetch the predetermined issue only. No substitution with nearby times."""
import csv
from sample import parse,ThreadPoolExecutor
def times():
    with open('../config/calendar.csv') as f:
        return [r['batch'] for r in csv.DictReader(f) if r['listed_1400']=='True']
if __name__=='__main__':
    with ThreadPoolExecutor(18) as pool:list(pool.map(parse,times()))
