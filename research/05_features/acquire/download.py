from sample import parse,ThreadPoolExecutor
from datetime import date,timedelta
def dates():
    for start in [date(2025,2,23),date(2026,2,20)]:
        for n in range(6 if start.year==2025 else 5):
            day=start+timedelta(days=n)
            if day!=date(2025,2,26):yield day.strftime('%Y%m%d')
def times():
    return [f'{day}{h:02}{m:02}00' for day in dates() for h in range(24) for m in range(0,60,15)]
if __name__=='__main__':
    with ThreadPoolExecutor(11) as t:list(t.map(parse,times()))
