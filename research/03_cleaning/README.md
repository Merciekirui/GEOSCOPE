# How I cleaned the market records

I kept missing sessions visible. Filling a gap with yesterday’s price creates a zero return that nobody observed. I also kept the clock for the quote separate from the clock for its release.

## What you can run here

Keep the [research folders](../README.md) together. From this directory, with Python 3.12 in a separate environment, run

```bash
python -m pip install -r requirements.txt
python verify.py --unit
```

The local checks cover returns, time zones and duplicate URLs. `build.py` expects the original archives in inputs and the supplemental extracts. It creates a SQLite database and summary tables. [questions.sql](questions.sql) shows how to inspect the schema and coverage. Raw observations, individual stories and model weights are excluded.
