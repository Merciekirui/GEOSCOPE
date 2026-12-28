# How I scored the oil forecasts

I used the median of the previous 22 valid moves as a reference. ARCH had the largest average absolute error in 2024, came second last in 2025 and beat the other rules on that measure in 2026. Compare the [annual scores](../../data/benchmarks.csv) before choosing a model.

## What you can run here

Keep the [research folders](../README.md) together. From this directory, with Python 3.12 in a separate environment, run

```bash
python -m pip install -r requirements.txt
python src/check.py --unit
```

The [methods](METHODS.md) explain the two release clocks. [News coverage](NEWS.md) describes the separate news sample. The following optional commands download dated ALFRED files with curl, check their hashes and rebuild the price comparison. Start in a clean copy without an input folder. Stop if a provider file differs.

```bash
python acquire/from_public.py
python src/model.py reproduction
python src/diagnostics.py reproduction
python src/check.py reproduction
```

Look in reproduction/scores.csv for the archive clock and annual results. The separate news audit needs the original text extracts.
