# How strong were the links to Brent?

My six-market series covers 26 Fridays. The four-week score averaged 9.24 points in January and February and 12.30 in March. On 13 March it reached the sample low. Two weeks later it reached the high. Comparing month ends alone misses that swing.

## What you can run here

Keep the [research folders](../README.md) together. From this directory, with Python 3.12 in a separate environment, run

```bash
python -m pip install -r requirements.txt
python -m unittest test_network
```

Read [weekly scores](../../data/weekly.csv), [capped scores](../../data/caps.csv) and [directional shares](../../data/links.csv) together. `src/network.py` fits the rolling models. `src/forecast.py` tests whether adding oil improves daily forecasts. A market can have a large weekly share and still be harder to forecast with oil.

The [input guide](DATA.md) and [methods](METHODS.md) explain the observation grids. For the six-market refit, supply the matching authorised index and the other original inputs. Omitting the index gives a smaller system.

```bash
python run.py --sp /path/to/SP500.csv --out replay
python check.py replay /path/to/SP500.csv
```

The output includes network.csv for all Friday windows and caps.csv for the upper-tail checks. The public caps table keeps only the six-market rows.
