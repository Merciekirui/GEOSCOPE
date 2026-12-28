# Where the observations came from

I kept a record of which provider supplied each series, what it measured and when I downloaded it. Start with the [source inventory](../../data/sources.csv) and [Kenyan releases](../../data/kenya_sources.csv).

## What you can run here

Keep the [research folders](../README.md) together. From this directory, with Python 3.12 in a separate environment, run

```bash
python -m pip install -r requirements.txt
python src/fetch.py fresh --list
```

Listing the sources makes no downloads. To request a new Brent file with network access, run `python src/fetch.py fresh --only DCOILBRENTEU.csv` in a separate copy. `src/audit.py` and `src/verify.py` require the original observations and manifest. A newer download may contain revised prices.
