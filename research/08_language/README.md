# Did the words help once I counted the stories?

I added document tone and headline sentiment separately to a model that already knew how many articles I found. I kept one batch per date, so a day without a match in that batch could still have had extensive coverage.

## What you can run here

Keep the [research folders](../README.md) together. From this directory, with Python 3.12 in a separate environment, run

```bash
python -m pip install -r requirements.txt
python src/check.py --unit
```

Compare the [errors](../../data/language.csv), [intervals](../../data/news_intervals.csv) and [narrower geopolitical screen](../../data/geopolitical.csv). The [sampling guide](SOURCES.md) and [methods](METHODS.md) explain the inputs. With the original observations, run `python src/experiment.py reproduction` followed by `python src/subsets.py reproduction` and `python src/audit.py reproduction`. Reader agreement still requires independent labels.
