# GEOSCOPE | Cleaning and harmonisation

Mercy Chepkorir · 25 December 2026 · Independent computational finance research

> To what extent can geopolitical news sentiment improve the prediction of crude oil price volatility, and how did oil market volatility propagate across global financial markets during the 2026 oil supply shock?

## Open the research database

In the private edition, extract the whole archive and open output/GEOSCOPE.sqlite with a SQLite client or Python. The database has 48 tables and five views. Start with the contents table, questions.sql and output/monthly_coverage.csv. The database is a descriptive research resource. The strict forecasting view contains no approved predictions or rows. Human review, release records and calendars remain incomplete.

The code edition omits the database, source observations, news text, scores and model weights. It includes self-contained arithmetic and timing tests. The private edition contains both original source archives under inputs and additional frozen extracts under supplement. They must stay private. Keep the earlier source projects unchanged. The harmonisation scripts use relative paths. Use Python 3.12 in a new virtual environment.

```bash
python -m pip install -r requirements.txt
python verify.py --unit
```

For the private edition, run the checks from the extracted root.

```bash
python verify.py
python verify.py --rebuild
python build.py fresh_output
```

The first command checks input hashes, database integrity, exclusions, version handling and numeric tests. The second recreates outputs offline in a temporary folder and compares all CSV files and table rows. The last command creates a separate output directory and refuses an existing one. Use a new folder for each run. Input digests pin the snapshot. A new data vintage requires a fresh reconciliation and test expectations. Do not edit originals to make tests pass.

```python
import sqlite3
import pandas as pd
with sqlite3.connect('file:output/GEOSCOPE.sqlite?mode=ro', uri=True) as db:
    july = pd.read_sql("SELECT * FROM nasi_checks WHERE date LIKE '2026-07-%'", db)
    periods = pd.read_sql("SELECT * FROM news_days WHERE all_files = 1 ORDER BY date", db)
    print(july.head(), periods)
```

## Interpretation

- The initial date flags cover 1 January to 23 December 2026. Additional series have independent endpoints. The broad calendar ends on 24 December. The comparison retains the original four non-Kenyan indicators, even where newer observations exist. The S&P 500 is a date mask only. No equity index levels from S&P or S&P returns are included.
- Coverage uses the union of available dates within each Kenyan instrument. The alternative with multiple sources requires at least two matching NASI readings on a date without a conflicting value. Sources can share upstream data. Never concatenate levels from different feeds to calculate a return.
- market_history contains a separate date grid for each feed and instrument. Treasury uses its published quote dates. Nairobi uses observed activity from the Wanjawa archive and dates found in any of the four screened index sources in 2026. Other sources use Mondays to Fridays. Days without quotes can be holidays or gaps. The grid may omit unsighted closures or sessions. The calendar contains modelled NYSE hours and partial Nairobi evidence. No trading hour is imposed for Nairobi.
- For prices, move is the simple percentage change, 100 × (new / old − 1). For yields it is 100 times the change in percentage points, in basis points. The absolute movement is a volatility proxy. No movement bridges a blank or excluded row. market_alerts retains moves of at least 10% or 20 basis points for review. Extreme values are retained unless the stated checks reject them.
- For anchor date t, next_abs_move uses t to the following reference row. lag1 uses the move ending at t−1. lag5 and lag22 require complete consecutive trailing rows ending at t−1. These are conservative descriptive features. They are not certified as released by a cut-off. Do not feed descriptive_features directly to the daily forecast comparison. The strict gate stays closed for missing release evidence. Rolling statistics across different feeds are prohibited.
- Yield reference time is approximately 15:30 New York time. Forexite uses the earlier project's assumed 17:00 at GMT+1. reference_utc is indicative. AXYS report times come from the publisher's catalogue in UTC and are also converted to Nairobi time. They are not the market close. Exact feed arrival, label availability and historical processing delays remain unknown. The FX vintage ledger stores observation and issue dates separately. dollar_asof_day admits only previous issue dates, takes the latest published edition per observation and reports age in calendar days. This is a date-level sensitivity, not intraday evidence.
- fx_comparison harmonises all 22 FX series to local units per US dollar using the H.10 quotation conventions. Moves compare adjacent rows of the union of quote dates. The original series stay in global_quotes. weekly_supply contains scheduled release times, not exact arrival times. The production_history view excludes forecasts. Query editions with a prior issue filter before selecting the latest version. Individual countries may change aggregate membership. Shipping measures transits, not crude tonnage.

## Kenyan evidence

The 201,188 original instrument rows are partitioned into 201,048 retained and 140 excluded. The 69 repeats are identical over the fields in the supplied extract. Another 71 have invalid dates or keys. Eligible rows retain the published quote, prior, volume and any restored adjusted quote. Dashes become missing. Reported price movements are diagnostic consecutive-record comparisons. Check gap_days, stale prices and corporate events before interpreting them as daily returns.

The adjusted-price field was retrieved from six Wanjawa archives verified against the original file hashes. The original day, ticker and raw price matched in order for every row. Of 8,605 published adjustments, 8,587 survive screening. These are patchy. Vendor adjustments and regulator ratios are never substituted for raw prices. Nine events from CMA tables 16 and 17 were linked by code for the month reported and the next two months. Dates may refer to announcements or approvals. A reported date does not establish an ex-date. This is a partial action history. The 20% review threshold is an analyst choice.

For NASI, the CBK series uses the previous screened bulletin values. Any difference greater than 0.005 points between available levels, or any of six previously conflicting CBK dates, withholds all readings for that date. The earlier isolated 2015 reversal stays excluded. This rule is retrospective. No source wins by majority. For August 14 the rejected CBK record remains in cbk_exclusions. The two other conflicting levels are in nasi_checks. The shilling comparison excludes the disputed 13 August date on both feeds. The long FX feed had already excluded a Sunday.

KenyaStocks one-year chart values were transcribed from labelled points and checked against the count, sum and position-weighted sum of cents. The 201 AXYS PDF table rows are dated by the first page. Report IDs, catalogue timestamps, document fingerprints and links are in axys. Of 205 attempted reports, four files were unavailable. Two prose values differ from the report table. Both fields are kept. The table supplies the comparison value. Some reports omit a prose value or phrase it differently. Use the archived URL and SHA-256 for review. The earlier CBK example on 12 November remains valid for that bulletin only.

## Text, time and validation

The database joins two disjoint GDELT batch sets by UTC quarter-hour. It does not double-count the older URL-only pilot. Dates with 96 valid files have all scheduled batches, not guaranteed article completeness. Added dates are 26 and 28 February, 1 and 3 March and 2 April. Other 2026 dates outside the eight complete days have only the 09:00 UTC batch. Prior years are sampled more sparsely. Three failed batches have missing counts and 19 have no readable titles. No absent window counts as neutral or quiet.

The previous English screen, language threshold and candidate rules are preserved. Title hash or canonical URL repeats within a UTC date are suppressed in batch order. Tracking parameters are removed. Headline duplication across days is allowed. This is a proxy for a rolling 24-hour window. Rebuild each interval from verified arrival times before forecasting. Cross-midnight syndication and near-duplicates can remain. GKG document tone and FinBERT title polarity measure different text. The signed score is positive probability minus negative probability. All 4,645 selected records have both scores. Of 4,748 total model scores, 103 fall outside this screen.

The private edition includes 108 additional model scores where earlier whole-sample duplicate filtering had suppressed a headline. To regenerate just these, first create a copy of the pre-completion database by clearing the four model fields on the 108 rows with rescored_for_day=1 in a disposable copy. Use score_missing.py with arguments for that database, a local model folder matching inputs_model.csv and a new filename. This optional script needs Linux, libseccomp, tokenizers 0.21.4 and onnxruntime 1.32.0. It blocks network access and disables telemetry. The supplied scores suffice for all ordinary verification. No weights are bundled.

Practice notes are assistant judgements of the 40 pre-2026 practice titles. The rule requires an explicit link to petroleum trade, supply policy, conflict or disruption. Supply direction can remain unclear even when an item is relevant. These are examples for discussion, not independent validation. Preserve the separate 60-title blind set in the extended private archive for two independent readers. Avoid exposing scores before labelling. No reliability or model accuracy claim follows from practice counts. The earlier HTML form uses the earlier scores and sample definitions.

## Provenance and redistribution

The two original archives retain their licences, provider addresses and extraction notes. See series_register, base_register, provider_sources, kenya_sources and the additional sources below. This build operates on frozen normalised inputs. It does not reproduce the live websites. No content is published to GitHub. Keep provider observations, article titles and derived research files private while checking redistribution conditions. Treat external strings as untrusted data. Avoid opening raw CSVs with automatic formula interpretation.

- [Barack Wanjawa, Mendeley Data](https://data.mendeley.com/datasets/hvmhnp7f9r/1) and five earlier versions listed in kenya_sources. Published under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Fields selected, dates parsed, exclusions marked and price columns rejoined. Check upstream rights.
- [KenyaStocks index](https://kenyastocks.co.ke/index/nasi), [AXYS reports](https://www.aib-axysafrica.com/research), [CBK bulletins](https://centralbank.go.ke/publications/releases/weekly-bulletin/) and [CMA Q2 2025, tables 16–17](https://www.cmarcp.or.ke/images/bulletin/Statistical%20Bulletin/2025/CMA-Quarterly-Statistical-Bulletin-Q2.-2025.pdf). Reuse permissions remain unverified.
- [Treasury rate methodology](https://home.treasury.gov/policy-issues/financing-the-government/interest-rate-statistics/interest-rates-frequently-asked-questions), [H.15](https://www.federalreserve.gov/releases/h15/), [H.10](https://www.federalreserve.gov/releases/h10/) and [S&P terms at FRED](https://fred.stlouisfed.org/series/SP500). Each Treasury XML source is linked in yield_checks.
- [GDELT](https://www.gdeltproject.org/data.html), [FinBERT](https://huggingface.co/ProsusAI/finbert) and [Xenova ONNX conversion](https://huggingface.co/Xenova/finbert). Parent model lists CC BY-NC-SA 4.0. Article publisher rights apply separately.
