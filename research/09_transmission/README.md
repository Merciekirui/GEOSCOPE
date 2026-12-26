# GEOSCOPE | Brent and cross-market volatility

Mercy Chepkorir · Independent computational finance research · Phase 9 · 25 December 2026

> To what extent can geopolitical news sentiment improve the prediction of crude oil price volatility, and how did oil market volatility propagate across global financial markets during the 2026 oil supply shock?

This phase addresses the second part. It separates shared forecast uncertainty from the practical value of earlier Brent information. The original full-day sentiment test remains open.

## The finding

The four-week model attributed 16.12% of gold forecast error variance and 10.39% of Nairobi equity forecast error variance to Brent on 27 March. Those shares were 6.77% and 6.22% on 27 February. The shilling’s share fell from 2.68% to 1.38%. The six-market net score peaked at 17.86 points in March and fell to 5.47 on 26 June. The estimates depend on the horizon and panel. Common news can explain an apparent connection.

For 2026, USD/KES was the only destination where adding an earlier Brent move reduced mean absolute error. The 1.81% gain failed the five-market correction and reversed with an older observation. Nairobi equity error rose 11.95%. A network link alone would be a poor reason to deploy the daily forecasting model.

[Research design](METHODS.md) · [Sources and reuse](DATA.md) · [Source ledger](sources.csv) · [Kenya credits](kenya_sources.csv)

## Run the public tests

Use Python 3.12. The code-only package contains no market observations, article text, private outputs or model weights. These tests check the direction of transmission, row scaling, order invariance and multiple testing.

```bash
python -m pip install -r requirements.txt
python -m unittest test_network
```

## Replay the private study

Start in the extracted project directory with its matching input folder. All runs verify the input manifest. Use a new output directory each time. The default run needs no network. It reproduces the Nairobi and FX networks and the four available forecast pairs. It reserves a fifth comparison for the omitted index. The private results folder already includes the original aggregate estimates for all panels.

```bash
python run.py --out replay
python check.py replay
python explorer.py replay review.html
```

For the full calculation supply the exact authorised index snapshot described in DATA.md. A changed snapshot is rejected to prevent silent changes to the historical sample.

```bash
python run.py --sp /path/to/SP500.csv --out replay_full
python check.py replay_full /path/to/SP500.csv
python explorer.py replay_full review.html
```

Open review.html locally. Pick a panel, then move across dates. Select a matrix cell to read the direction. Changing panels changes the conditioning variables. Avoid joining two lines across that boundary.

## Find an answer in the private results

| Question | CSV files in results |
| --- | --- |
| What changed each Friday? | network, edges, windows, counts |
| What about extreme observations and lagged links? | caps, lags, rolling |
| Did the shilling move more during March? | events |
| Did Brent reduce next-move errors? | scores, uncertainty, largest_errors |
| Which dates, predictors and fits were eligible? | eligibility, fits, timing, paired |
| What news coverage was added? | archive |

The code uses checksums, explicit coverage boundaries and paired dates. The independent checks use statsmodels to refit the milestone VARs and verify all horizons, the direction of shares, HAC standard errors and Holm adjustments. They also check feature ages and reproduce non-index gains from the daily errors. No causal or live forecasting claim follows from these tests.
