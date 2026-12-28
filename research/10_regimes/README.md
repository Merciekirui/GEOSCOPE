# Does the answer depend on the tone of the news?

When I grouped weeks by document tone, Brent’s score changed sign between the two groups. When I used headlines, both groups had positive scores. The [state estimates](../../data/states.csv) show why I would hesitate to predict the direction from sentiment.

## What you can run here

Keep the [research folders](../README.md) together. From this directory, with Python 3.12 in a separate environment, run

```bash
python -m pip install -r requirements.txt
python -m unittest test_network
```

[Methods](METHODS.md) and [data](DATA.md) explain the group definitions and calendar. `src/weekly.py` forms adjacent pairs before assigning groups. `src/daily.py` fits the shilling hybrid. `src/shilling.py` checks its forecasts. The model uses the market and VAR routines in the adjacent transmission folder. With matching inputs run `python run.py --out replay --sp /path/to/SP500.csv`, then `python check.py replay /path/to/SP500.csv`.
