# Which inputs could I have known?

For each price I checked which release came before the forecast. For news I separated files with no matches from missing files. I excluded outcomes that had yet to become known when I fitted the model.

## What you can run here

Keep the [research folders](../README.md) together. From this directory, with Python 3.12 in a separate environment, run

```bash
python -m pip install -r requirements.txt
python code/check.py --unit
```

The [dictionary](DICTIONARY.md) lists units and timing conventions. `code/core.py` builds lagged returns and checks collinearity. `code/timing.py` selects eligible records. To regenerate features with the original inputs, use `python code/build.py fresh_results` in a separate working copy.
