# GEOSCOPE | Geopolitical news and Brent volatility

Mercy Chepkorir · Independent computational finance research · Phase 8 · 25 December 2026

> To what extent can geopolitical news sentiment improve the prediction of crude oil price volatility, and how did oil market volatility propagate across global financial markets during the 2026 oil supply shock?

This experiment studies the first part of the question. It adds sentiment to a price and volume model on matched dates. The international and Kenyan transmission tests are separate. [Methods and scope](METHODS.md) · [Source and refresh guide](SOURCES.md)

## Decision

We found no reliable improvement from sentiment in a fixed-time sample. The strongest reason to keep investigating is coverage. We collected 1,282 issues of the Global Knowledge Graph, one at 14:00 UTC on the calendar day before each sampled anchor. A single issue and the full day had document-tone correlation of only 0.48 over 28 days with paired scores. The original 24-hour hypothesis remains untested.

| 2026 model | Price only | Price + volume | Add document tone | Add FinBERT |
|---|---:|---:|---:|---:|
| Ridge | 2.1296 | 2.1326 | 2.1381 | 2.1314 |
| Random forest | 2.2585 | 2.2632 | 2.2504 | 2.2499 |

Values are mean absolute errors in percentage points over 243 intervals ending by 22 December 2026. The last two columns use the same volume baseline and add one signal each. Both forest extensions still have larger errors than the price-only ridge. Every main 2026 gain interval crosses zero. This retrospective comparison uses a broad oil and supply screen. The narrower geopolitical subset is an exploratory sensitivity.

## Run locally

The code edition is suitable for a public repository. It contains methods, collection scripts, forecasting code and tests. Keep the private research edition and the separate review packet out of version control. The frozen replication begins from compact private extracts and requires no live news service, model weights or downloads after the dependencies are installed.

Use Python 3.12 from the extracted GEOSCOPE folder with assertions enabled.

```bash
python -m pip install -r requirements.txt
python src/check.py --unit
```

In the private edition, check the recorded study with the following command.

```bash
python src/check.py results
```

To rerun the analysis from the frozen inputs, choose a fresh output folder.

```bash
python src/experiment.py reproduction
python src/subsets.py reproduction
python src/audit.py reproduction
python src/check.py reproduction
python src/compare.py results reproduction
```

Two runs produced byte-identical copies of all 15 analytical CSVs on the study machine. The supplied comparison allows small numerical differences on another processor. The independent checks reconcile the target intervals, eligible dates, headline counts, missing issues, monthly refit boundaries and annual errors. Re-estimating the 5 March 2026 forecast after changing observed prices from that date onwards and later news fields left all eight primary predictions unchanged.

## How to examine the results

- **scores.csv** gives errors by method, news delay and period. Start with ridge, delay 0 and period 2026. In **bootstrap.csv** filter base to volume to isolate the two sentiment comparisons. The added column names the extension.
- **predictions.csv** retains individual forecasts, realised absolute movements, dates, last visible prices by date and the extreme-negative flag. **training.csv** gives fit dates, mature sample sizes and training-only thresholds. **subset_predictions.csv** and **subsets.csv** preserve both post-hoc variants.
- **issues.csv** tracks all scheduled issues and features. **annual.csv** summarises them. **context_only.csv** joins final-vintage daily risk indices for description. No index is a forecasting input.
- **complete_days.csv** tracks the separate full-day archive, including four older days without titles. **february2022.csv** gives three additional full days. **issue_vs_day.csv** compares 29 overlapping dates, with 28 usable tone pairs.
- **strict_gate.csv** reports the evidence still needed for the primary hypothesis. **metadata.csv** contains the publisher audit. **external.csv** reports the independent corpus check.

## Independent reading

There are no completed human labels. Use the separate private review packet with two independent readers. After pilot calibration and both blind exports, use the private edition to calculate agreement. Keep the key, model outputs and adjudication files away from the readers during blind assessment.

```bash
python src/agreement.py returned_csv_folder input/review_key.csv adjudication
```

The script requires A_Blind.csv and B_Blind.csv in the chosen folder. It validates the 60 item IDs, responses and reader identifiers. It reports class counts, raw agreement and Cohen’s kappa, then lists disagreements. Supply direction is scored only where both readers consider the item relevant. An undefined kappa stays blank. Archive independent responses before discussing disagreements.
