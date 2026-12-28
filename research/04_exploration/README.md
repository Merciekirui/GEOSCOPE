# What changed in March?

I measured the size of each move before comparing months. Otherwise a large rise and a large fall could cancel each other. For Kenyan markets I kept the observation dates supplied by each provider.

## What you can run here

Keep the [research folders](../README.md) together. From this directory, with Python 3.12 in a separate environment, run

```bash
python -m pip install -r requirements.txt
python code/check.py --unit
```

Run the [Brent notebook](../../notebooks/01_Brent.ipynb) for the published chart. `code/research.py` calculates event summaries, pairwise correlations and diagnostics from cleaned inputs. `code/text_analysis.py` describes the sampled news days. Those days alone cannot support a daily forecast.
