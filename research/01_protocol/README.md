# How I compare two forecasts

I score both forecasts on the same dates. If a news file is missing, I remove that date from both sides. Otherwise a model could look better simply because it skipped difficult days.

## What you can run here

Keep the [research folders](../README.md) together. From this directory, with Python 3.12 in a separate environment, run

```bash
python -m pip install -r requirements.txt
python -m unittest test_design
```

The synthetic panel in `test_design.py` exercises timing, pairing and multiple testing. `compare.py` expects prepared market observations. The continuous news history I originally wanted could not be verified. The [paper](../../docs/paper.pdf) explains the smaller retrospective test.
