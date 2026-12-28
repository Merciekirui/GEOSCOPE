from datetime import date,timedelta
def full_times():
    """Enumerate the quarter-hour batches needed to cover the selected UTC days."""
    return [(date(2022,2,26)+timedelta(days=i)).strftime('%Y%m%d')+f'{h:02}{m:02}00'
            for i in range(8) for h in range(24) for m in range(0,60,15)]
