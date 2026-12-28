# Did machine learning beat the median?

I chose XGBoost using the 2024 and 2025 results. The [monthly errors](../../data/months.csv) show how much of the 2026 improvement came from August. I also compared an equal blend of XGBoost and GARCH with the median. The shilling experiment uses a different pair of models.

## What you can run here

Keep the [research folders](../README.md) together. From this directory, with Python 3.12 in a separate environment, run

```bash
python -m pip install -r requirements.txt
python src/check.py --unit
```

Read the [training design](METHODS.md) and [news coverage](NEWS.md). To rebuild the price experiment, use a separate copy of the complete research tree with curl and a fresh input directory created by the first command. The reference calculation imports the econometric model from the adjacent folder.

```bash
python acquire/from_public.py
python acquire/reference.py
python src/experiment.py reproduction
python src/explain.py reproduction
python src/check.py reproduction
```

The explanation script checks each contribution against the fitted forecast. The separate article analysis needs the original extracts.
