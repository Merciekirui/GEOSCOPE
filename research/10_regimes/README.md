# GEOSCOPE | Sentiment, market regimes and oil risk

Mercy Chepkorir · Phase 10 · 26 December 2026

> To what extent can geopolitical news sentiment improve the prediction of crude oil price volatility, and how did oil market volatility propagate across global financial markets during the 2026 oil supply shock?

## Main findings

Brent moved more after unusually negative sampled news. The average absolute movement was 3.68% compared with 3.18% on other covered days. Across 243 matched 2026 forecasts, adding tone to the price and reporting-volume model increased mean absolute error by 0.26%. The single-issue test could not establish a forecasting advantage.

- The fitted high-volatility probability rose from 0.10% on 27 February to 98.10% on 6 March. The filter uses observed weekly Brent moves. News does not enter the filter.
- In the five-market model the four-week Brent net score was 12.29 points lower in the lower-tone group. The ordering persisted through 17 quarter omissions. Switching to FinBERT changed the sign of the lower group’s score. Estimated shares cannot identify an isolated supply shock.
- Adding earlier Brent movements did not reliably help more on unusually negative days. Nairobi had only 13 qualifying tail observations.
- In 231 shilling forecasts a residual forest reduced error by 18.29% relative to ridge using the same inputs. Its error exceeded that of the simple rolling median by 12.73%. The latter comparison was added after seeing the model result.

[Methods](METHODS.md) · [Data and reproduction](DATA.md) · [Sources](sources.csv) · [Nairobi credits](kenya_sources.csv)

## Public tests

Use Python 3.12 from the extracted root. The code package contains no observations or model weights.

```bash
python -m pip install -r requirements.txt
python -m unittest test_network
```

## Reproduce the study privately

The private edition contains the matching input folder, original aggregate estimates and non-index daily paths. Use a new output directory per run. The default offline replay excludes the S&P 500 and includes the Kenya and Extended panels. Run the following from the extracted root.

```bash
python run.py --out replay
python check.py replay
python explorer.py replay review.html
```

For the full calculation supply the exact permitted local index snapshot listed in DATA.md.

```bash
python run.py --sp /path/to/SP500.csv --out replay_full
python check.py replay_full /path/to/SP500.csv
python explorer.py replay_full review.html
```

Open review.html offline. To view the original estimates directly, run python explorer.py results review.html in the private edition. The --weekly-only option to run.py skips daily modelling and produces a reduced set of CSVs for check.py. The explorer requires a complete run.

## Results guide

| Question | Files under results |
| --- | --- |
| When did Brent enter the higher-volatility state? | markov.csv, markov_fit.csv, week_states.csv |
| Which links depended on news tone? | networks.csv, edges.csv, week_pairs.csv, omit_quarter.csv |
| How were extreme moves related? | tails.csv, quantiles.csv |
| Were forecasts better and by how much? | scores.csv, inference.csv, conditions.csv |
| Which dates were included? | fits.csv, schedule.csv, predictions.csv |
| Did the shilling gain depend on the benchmark? | kes_summary.csv, kes_diagnostic.csv |
| Which full days were added? | archive.csv |

The full-day sentiment hypothesis remains unresolved. The next study should lock all settings before a fresh evaluation period and collect independently labelled oil-specific text with auditable release times.
