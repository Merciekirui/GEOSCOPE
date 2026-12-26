# GEOSCOPE | Daily forecast comparisons

Independent computational finance research by Mercy Chepkorir. This code implements the paired model comparisons in the proposed methodology. It works on a prepared panel. It does not fetch articles, establish publishers’ rights, reconstruct market calendars or estimate a causal effect.

> To what extent can geopolitical news sentiment improve the prediction of crude oil price volatility, and how did oil market volatility propagate across global financial markets during the 2026 oil supply shock?

## Run offline

Use Python 3.12 and install requirements.txt. From this folder run the following commands. The second command creates a disposable example with artificial features and outcomes. The third requires a new output directory.

```bash
python -m pip install -r requirements.txt
python test_design.py
python -c "from test_design import fixture; fixture().to_csv('synthetic.csv',index=False)"
python compare.py synthetic.csv demo
```

Synthetic dates span business weekdays, including some holidays. They test software behaviour only. For the study replace synthetic.csv with the audited private CSV and use a fresh folder. Do not upload the inputs or outputs to a public repository.

## Data contract

One row per target interval. Times must include Z or an explicit UTC offset. Provide each row as it would have appeared at its cut-off, except the eventual outcome and its release time. Keep the source, vintage and exclusion ledger separately. Use one fixed series definition per code.

| Field | Meaning |
| --- | --- |
| market | BRENT, SP500, NASI, USDKES, US10Y or XAUUSD |
| cutoff | Forecast instant, no later than the start of the full target interval |
| start, end | Reference instants of consecutive valid observations used in the return |
| last_input_at | Latest actual availability across all selected features, news versions, processing and feed checks |
| label_at | Earliest time both underlying outcome observations were available |
| audited | 1 only after the source, timing, calendar and completeness checks pass |
| y | Absolute percentage price change or absolute yield change in basis points |
| own1, own5, own22 | Latest released target magnitude and trailing averages of 5 and 22 released magnitudes |
| count | Number of unique relevant documents in the preceding 24 hours |
| tone | Mean score, blank precisely when verified count is zero. Exclude outages upstream |
| common | Latest released absolute percentage change in DTWEXBGS. Required for non-Brent rows |
| oil1 | Latest released absolute Brent percentage change. Required for non-Brent rows |

Start in 2015 or at the later common start of each comparison. Rows through 2023 supply initial history. Expanding monthly fits use targets released before the first forecast in the month. Inputs are standardised on those rows only. Require 252 mature pairs, including 100 covered dates. Build separate panels by market if a new series starts late. If coverage is too short, document a revised evaluation start and adjust the evaluation filter before running that separate analysis. The script rejects a month without sufficient history. It cannot verify the truth of supplied timestamps.

## Reading the files

pairs.csv contains the same target for each forecast pair. Base and extended are movement forecasts. Gain is baseline absolute error minus extended absolute error. The annual scores use 5- and 10-observation circular blocks. For H1 the new feature is tone. For H2 it is oil1. H3 reuses H2 forecast pairs, comparing average gains on the bottom tenth of covered tone readings against other covered dates. Each month the threshold is estimated on the training sample. A tie at the boundary counts as negative.

H3 effect is low_gain minus other_gain, the difference of two average gains in target units. Its base_mae and extended_mae columns summarise all covered pairs and do not measure this difference. For H1 and H2 a positive gain_pct denotes lower error. A blank percentage can also reflect a zero baseline error. Scores report one-sided centred bootstrap p-values and Holm-adjusted values by year and hypothesis. Unavailable members still count towards the five planned H2 and H3 comparisons. Blank inferential fields mean the sample or resampling support was insufficient. Annual 2024 and 2025 summaries are diagnostic. All 2026 tests are retrospective.

The scripts cover the primary ridge comparisons only. Benchmarks, calendar construction, reverse tests and connectedness are distinct analysis steps described in the protocol. Keep an audit trail of all departures from the proposed settings.
