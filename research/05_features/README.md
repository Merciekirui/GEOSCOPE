# GEOSCOPE | Feature engineering and validation

Mercy Chepkorir · Independent computational finance research · Phase 5 · 25 December 2026

> To what extent can geopolitical news sentiment improve the prediction of crude oil price volatility, and how did oil market volatility propagate across global financial markets during the 2026 oil supply shock?

This stage prepares variables and tests whether historical observations can be aligned. No estimator has been fitted. All of 2026 remains retrospective. H1 compares forecasts using news volume with and without document tone. H2 adds prior Brent movement to each destination model. H3 compares the H2 gain across negative and other covered periods. All three remain untested.

## Editions and execution

The source edition contains Python, tests and documentation. Keep the separately supplied private files, reader materials and original datasets outside the public repository. The source edition has no raw observations or model weights. Input redistribution remains subject to provider terms.

From the extracted folder with Python 3.12, use an isolated environment and run the unit checks.

```bash
python -m pip install -r requirements.txt
python code/check.py --unit
```

The private release includes inputs, original digests and expected analytical results. The check rebuilds into a temporary directory, validates input hashes and compares every table. For another copy, pass a fresh output directory. Do not run with Python optimisations that disable assertions.

```bash
python code/check.py
python code/build.py fresh_results
```

Use the included metadata to identify the input feeds and dates. The entry point for a single-market investigation is results/brent_features.csv. Its 120 non-key columns include dates, flags and audit fields. They are not a list of 120 independent predictors. Use coverage.csv and DICTIONARY.md. Keep targets separate and never pass the full feature table indiscriminately to an estimator.

## Decisions before modelling

- Compute returns on each original source grid. Never forward-fill or splice markets. Retain the Phase 4 holds. Historical flags can reflect later source comparisons and are for research only. Keep Wanjawa and KenyaStocks as distinct Nairobi feeds. Gold remains exploratory. The US equity series is omitted from the daily inputs. The earlier aggregate correlations cannot recreate its returns. See [S&P terms](https://fred.stlouisfed.org/series/SP500).
- The intended cut-off is the reference instant at the start of the next full local price interval. Observations, archive appearances, arrival and feature-processing time differ. This release uses calendar proxies. It deliberately fails closed for real forecasts. Orders of release remain unverified for most observations.
- Check the source of a price before assuming its date was known. The US [ALFRED catalogue](https://alfred.stlouisfed.org/series/downloaddata?seid=DCOILBRENTEU) provides historical versions. Only use the most recent edition dated strictly before an anchor in the edition sensitivity. See [ALFRED documentation](https://alfred.stlouisfed.org/help). The date alone cannot prove intraday availability elsewhere.
- Compare H1 on exactly the same sample with identical volume inputs. Document tone is primary. FinBERT headline polarity is secondary and does not measure disruption direction. Repeated editions, title selection, uncertain timestamps and near-duplicates remain risks. The 24 complete days are selected for coverage checks. No inference about overall news prevalence is warranted.
- The model requires at least 252 mature training pairs including 100 dates with news before a monthly fit. Report H1 or H2 only with 60 matched targets and H3 only with 20 covered dates in each group. Derive the lower tenth of covered training tone only at the monthly fit. No threshold is estimated here. No scaler, imputation, parameter fit or feature selection uses later outcomes.
- Before fitting, reconstruct the rolling 24 hours preceding each local cut-off, verify arrival and score readiness, check feed continuity and re-deduplicate within the window. Use independent annotations, review disagreements and document unresolved titles. Expand development-period news first. The present absence of full days in 2015 to 2023 prevents training even when prices are available.

## Source audit and optional collection

The default replication begins with private extracts. It requires no live downloads. The preparation scripts document optional source steps. Run them only on a fresh working copy. Remote content can change. Do not replace frozen inputs or change checksums to mask a mismatch.

1. code/extract.py takes three paths, the Phase 3 database, the Phase 4 private root and a staging directory. It reads the original database in read-only mode and reapplies the Phase 4 exclusion dates. The private results carry selected records and series metadata. Some historical Nairobi flags reflect a subsequent reversal or bulletin conflict. The technique is suitable only for retrospective comparison.
2. The archived catalogue lists date options from the ALFRED download pages for DCOILBRENTEU, DCOILWTICO, DGS10 and DTWEXBGS. Only Brent has edition values in this release. In the private root, acquire/vintages.py requests the catalogued Brent files since December 2024. acquire/freeze.py keeps prices since September 2024, with a per-file URL and digest. Dates earlier than the first complete edition are left out of the visibility analysis. Printed FRED update times for the latest snapshots were converted from Chicago time to UTC. These are snapshot timestamps only.
3. From acquire, download.py requests 960 quarter-hour GDELT files using curl. It stores compressed-file hashes and extracted title metadata, retries missing batches on rerun and keeps failures distinct from zeros. score.py expects all files and hashed model files in acquire/raw, named as in input/model_hashes.csv. The optional classifier uses Linux libseccomp, langid 1.1.6, tokenizers 0.21.4 and onnxruntime 1.32.0. Inference runs with socket access disabled. It sorts titles by record within each UTC day and scores up to 16 at a time. A new day always starts a new batch. Model quantisation can change scores with batch membership. The original-day rescore requires the underlying 5,440 private titles, which are excluded from this archive. The archived probabilities, previous signed score and dated batch hashes support the offline analysis.
4. The screen requires an oil term, supply or geopolitical context, English confidence at least 0.90 and no excluded oil type. Within a UTC date the earliest occurrence of a normalised title or canonical URL suppresses repeats. Day boundaries can still duplicate wire reports. Two readers must work independently on the separate review pack. It preserves the original individual titles in shuffled order without model output. Use code/agreement.py only after both finish.
5. The publisher audit extends the earlier 65-URL check by up to one previously unchecked candidate per date and selected publisher across the 14 original days. It compares the archived title to the HTML or Open Graph title, then requires a timezone-bearing article publication tag. The two samples are selective. Current pages can be revised. No historical readiness is inferred. AXYS catalogue times and EIA schedules are evidence of reporting conventions, not feed arrival logs. No timestamp is inferred from a missing tag.

## Provenance

See sources.csv, kenya_sources.csv, events.csv, the edition and batch ledgers and the three-page research report. Source families include [EIA spot prices via FRED](https://fred.stlouisfed.org/series/DCOILBRENTEU), [weekly petroleum supply](https://www.eia.gov/petroleum/supply/weekly/schedule.php), [US Treasury](https://home.treasury.gov/resource-center/data-chart-center/interest-rates), [Federal Reserve H.10](https://www.federalreserve.gov/releases/h10/), [CBK](https://centralbank.go.ke/publications/releases/weekly-bulletin/), [Frankfurter](https://frankfurter.dev/), [KenyaStocks](https://kenyastocks.co.ke/index/nasi), [Wanjawa, Mendeley Data](https://data.mendeley.com/datasets/hvmhnp7f9r/1) (CC BY 4.0, dates filtered, levels screened and transformed), [Forexite](https://www.forexite.com/free_forex_quotes/forex_history_arhiv.html), [PortWatch](https://portwatch.imf.org/), [GDELT](https://www.gdeltproject.org/data.html), [ProsusAI FinBERT](https://huggingface.co/ProsusAI/finbert) and [Xenova](https://huggingface.co/Xenova/finbert). GPR follows Caldara and Iacoviello (2022), Measuring Geopolitical Risk, American Economic Review 112(4), 1194–1225, [daily data](https://www.matteoiacoviello.com/gpr.htm). Consult provider rights before distribution. Treat text columns as untrusted and disable spreadsheet formula interpretation.
