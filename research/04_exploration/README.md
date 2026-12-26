# GEOSCOPE | The 2026 oil shock

Mercy Chepkorir · Independent computational finance research · Exploratory analysis, 25 December 2026

> To what extent can geopolitical news sentiment improve the prediction of crude oil price volatility, and how did oil market volatility propagate across global financial markets during the 2026 oil supply shock?

The case study compares market movements before 28 February, from 28 February through 31 March, and from 1 April through the last available observation. The [EIA account](https://www.eia.gov/todayinenergy/detail.php?id=67424) anchors the chronology. The [IEA announcement](https://www.iea.org/news/iea-member-countries-to-carry-out-largest-ever-oil-stock-release-amid-market-disruptions-from-middle-east-conflict) dates the emergency stock decision. Continuing disruption is possible in the later window.

The two questions require different evidence. This stage measures co-movement and describes how tone varied on selected dates. A simultaneous correlation does not establish direction, transmission or predictive improvement. All of 2026 is retrospective. The three forecast hypotheses remain open.

## Run locally

Use Python 3.12 in an isolated environment. Both editions include the analytical code and synthetic tests.

```bash
python -m pip install -r requirements.txt
python code/check.py --unit
```

The private release contains the frozen inputs, 13 results tables and presentation template. Keep that edition, the report and the dashboard private pending provider permissions. The code edition excludes all input and result files as well as the snapshot-specific presentation. It is the starting point for a public repository. No source dataset, headline text or model weight is bundled in the code edition.

In the private release, run from the extracted root. The default check verifies input digests, recomputes the analysis in a temporary directory, compares every result table and cross-checks selected results with independent arithmetic.

```bash
python code/check.py
python code/display.py
```

Open the resulting HTML in a modern browser. It operates offline. The period selector controls the oil chart, its summary and the correlation matrix. Other sections have separate controls. Print mode gives a fixed five-page report on the original snapshot. The text contains snapshot-specific numbers and requires editorial review for a new vintage. The print test uses Playwright 1.62 and Chromium with Lato installed. Set CHROME to an existing browser binary if desired.

```bash
python -m pip install playwright==1.62.0
python -m playwright install chromium --only-shell
python code/print_report.py
```

## Audit trail

- Run `python code/extract.py path/to/GEOSCOPE.sqlite new_inputs` to extract the Phase 3 contribution from an existing research database. The 2026 WTI series is in global_quotes. Earlier feeds and market labels are unchanged. The private files contain the resulting subset, with new observations held separately.
- Run `python code/bulletins.py pdf_directory new_bulletins.csv` with Poppler installed and the original filenames listed in bulletins.csv. Tables are located by heading. For example, the 10 July edition uses 2 and 7 instead of 1 and 6. The PDF hashes, URLs, publication dates and table numbers accompany every observation. Overlapping editions are retained. Bulletin dates more than 18 days after the observation are screened out. Other disagreements involving the two-decimal Kenyan data are withheld, including prior holds. An additional independent check of 6 October NASI is available in [Serrari’s 7 October brief](https://serrarigroup.com/ke/market-brief/2026-10-07). It was excluded from the numerical series to preserve source consistency.
- Run `python code/research.py` and `python code/text_analysis.py` only on a working copy to regenerate results. The SP500 contribution uses saved aggregate statistics. To re-estimate these aggregates, pass a separately authorised FRED file to research.py on a copy. The required header is observation_date,SP500. The script checks 2026 dates and writes aggregate statistics and a hash. See [S&P terms](https://fred.stlouisfed.org/series/SP500). The ordinary replay checks the saved statistics as inputs. It does not retrieve prices.
- The Phase 3 news inputs cover eight complete days. We added 571 successful files and reused five from the original sample for another six complete days, including one historical date. The analysis deliberately omits partial days. The combination has 1,344 distinct batches, 1,744,409 records and 5,440 title candidates after screening. The 2026 subset has 1,585,639 records and 5,349 candidates. The single 2025 date checks retrieval only. Do not add totals from earlier reports because they include overlapping batches and partial days.
- Acquisition scripts document the additional GDELT pass. Ordinary replication starts from the frozen, scored extracts. For a fresh acquisition on a separate Linux copy, run inside acquisition with the Phase 3 database named GEOSCOPE.sqlite. Install curl, libseccomp, langid 1.1.6, tokenizers 0.21.4 and onnxruntime 1.32.0. Provide the three files in raw under the exact filenames recorded in data/model_hashes.csv. Run download.py, then score.py, which restricts network access during inference and will rewrite the two new input tables. This optional collection downloads hundreds of archives. Upstream revisions or quantisation can change results. Keep intermediate title files private.
- The first filter matches oil, Brent, crude, petroleum, OPEC or WTI in a page title. A second rule requires geopolitical or supply terms and removes selected non-petroleum oils. English language confidence must reach 0.90. Within each UTC date, earlier matches on a normalised title or canonical URL suppress repeats. Near-duplicates and cross-day syndication can remain. FinBERT assigns the most probable class and reports positive probability less negative probability as a separate score. GDELT tone uses the document. Intensity divides screened candidates by all readable titles across languages, multiplied by 10,000. Publisher mix can change it.
- The publisher check took up to six earliest matching records per selected domain from 26 February to 3 March. Of 65 sampled URLs, 52 returned a page and 24 exposed an article:published_time tag. Six matched the archived title exactly against the page or Open Graph title. This convenience sample gives no population accuracy estimate. The historical scored version remains unverified. The blind review set was untouched.

## Reading the results

| Table | Use |
| --- | --- |
| panel, windows | Fixed-feed levels, signed changes, absolute moves, sample sizes, means, tails and endpoints |
| event, spread | Exact endpoint comparisons from 27 February and Brent less WTI in dollars per barrel |
| pairs, rolling | Pairwise Pearson and Spearman estimates, absolute co-movement and trailing 20-pair estimates |
| diagnostics, cusum | Test statistics, p-values, distribution shape and cumulative deviations |
| news, risk | Full-file-day counts and scores, daily geopolitical risk series ranked by level |
| bulletin_ledger, reconcile_NASI, reconcile_USDKES | Source editions, conflicts and exclusions |

Reference grids are weekdays for the oils, foreign exchange and exploratory gold, reported Treasury dates for rates and observed Nairobi sessions for NASI. Do not fill blanks. Prices use 100 times the proportional change. Yield moves use 100 times the percentage-point difference. All currencies are local units per US dollar. Matched moves share start and end dates, with period assigned by end date. Local observation times differ. The 20-pair rolling windows can span different lengths of calendar time. The omit_largest_a column removes ties at the maximum absolute move of the first named series. Only pairs with at least eight observations appear. An endpoint change uses the exact quotes even if there are gaps in between.

ADF includes an intercept and selects up to ten lags by AIC. KPSS tests level stationarity with automatic bandwidth and bounded p-values from 0.01 to 0.10. Ljung-Box tests use five lags on moves and their squares. ARCH LM uses five lags on demeaned changes. Levene uses group medians. Jarque-Bera tests normality. A cumulative deviation scan reports an exploratory split with at least 20 observations on either side. All diagnostics operate on valid observations in order, so gaps compress time. No multiple-test correction or break-date inference is claimed. Sample sizes, changing variance and serial dependence constrain interpretation.

## Data credits and further work

See metadata.csv, events.csv and the supplement ledgers for source links. Data include EIA via FRED, US Treasury, Federal Reserve H.10, CBK, Frankfurter, [KenyaStocks](https://kenyastocks.co.ke/index/nasi), [AXYS](https://www.aib-axysafrica.com/research), [Barack Wanjawa](https://data.mendeley.com/datasets/hvmhnp7f9r/1) (CC BY 4.0, screened and transformed), Forexite, [GDELT](https://www.gdeltproject.org/data.html), [FinBERT](https://huggingface.co/ProsusAI/finbert) and [Xenova](https://huggingface.co/Xenova/finbert). Caldara and Iacoviello (2022), Measuring Geopolitical Risk, American Economic Review 112(4), 1194–1225, [daily index](https://www.matteoiacoviello.com/gpr.htm). Source rights remain with providers. Treat external URL fields as untrusted data.

The next decision is whether enough comparable, independently reviewed daily news is available. Expand pre-event history, record arrival and score-ready times, preserve revisions and label relevance independently. Compare volume-only and signed-tone models on identical later dates only after those checks. No causal or forecast verdict follows from this release.
