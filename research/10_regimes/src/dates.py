from datetime import date,timedelta
def full_times():
    return [(date(2022,2,26)+timedelta(days=i)).strftime('%Y%m%d')+f'{h:02}{m:02}00'
            for i in range(8) for h in range(24) for m in range(0,60,15)]
