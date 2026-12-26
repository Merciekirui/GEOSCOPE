from datetime import date,timedelta
def full_times():
    return [(date(2022,3,6)+timedelta(days=i)).strftime('%Y%m%d')+f'{h:02}{m:02}00'
            for i in range(6) for h in range(24) for m in range(0,60,15)]
