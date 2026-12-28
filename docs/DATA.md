# Dataset inventory and field guide

Each CSV in [data](../data/) has one header. Blank inference fields indicate insufficient support. Dates are ISO calendar dates. No daily prices, returns, raw headlines, reviewer labels or model weights are required for the public analysis.

## Market and text inputs

| Input | Frequency and coverage used | Transformation, risk and purpose |
| --- | --- | --- |
| EIA Brent spot via FRED and ALFRED | Weekdays from January 2015. 621 editions. Evaluation ends 22 December 2026 | USD per barrel to absolute simple returns. Earlier editions protect the version clock. The issue date cannot identify the hour of arrival. |
| CBK USD/KES via Frankfurter | Business days, January 2015 to December 2026. 231 eligible 2026 pairs through 18 December | KES per dollar. Use absolute percentage changes. Historical values are retrospective. |
| Wanjawa NASI | Observed sessions from 2015 to June 2026, 113 evaluation pairs in 2026 | Select and align the index from six releases, retain holes, calculate absolute returns. No valid observations in January to May 2022 in the assembled long grid. Annual file publication can follow the observations. |
| S&P 500 price index | Weekday series from 27 December 2016 to 23 December 2026, 237 evaluation pairs | Source rights belong to S&P DJI. The exact local snapshot is required for the full refit. Only aggregate estimates and method details appear here. |
| Treasury 10-year yield | Reported sessions, 244 evaluation pairs through 23 December | Multiply the absolute change in percentage yield by 100 to obtain basis points. Yield changes differ from bond returns. |
| Forexite XAU/USD | One quote at 17:00 archive time per eligible day, December 2023 to December 2026, 249 evaluation pairs | A gold proxy with gaps and a different observation clock from other markets. |
| Broad US dollar index | Archived daily movements | Control for concurrent currency conditions. Reconstruct the earlier edition and use adjacent weekdays. |
| GDELT GKG | 1,297 scheduled weekday anchors in 2022–26, 1,282 usable prior-day issues | Restrict English oil and supply or geopolitical titles. Deduplicate within each issue. Full-day samples remain separate. |
| Quantised FinBERT and CrudeOilNews | Static model and external event annotations | Score headlines and compare sentence polarity with the narrower event label. Neither provides human validation of this project’s sample. |

The [source register](../data/sources.csv) gives series keys, names, providers, URLs, frequencies and source units. The [Kenyan register](../data/kenya_sources.csv) records the period used, original release date, author, DOI, URL, licence and terms. NASI_short is an auxiliary feed. WTI, international currencies, GPR and FiQA in the register served earlier comparisons or contextual checks. They are outside the main six-market model. The dollar series is a regression control. Links for the external corpus, GDELT and FinBERT appear on the [paper’s reference page](paper.pdf).

## Public tables

Each row below describes one CSV. MAE and RMSE refer to movement errors in percentage points except for US10Y, which uses basis points. Lower is better. A positive gain favours the added predictor. Forecast period assignments follow the target endpoint. The terms low and high below describe interval bounds unless stated otherwise.

| File | Grain and field definitions |
| --- | --- |
| [brent](../data/brent.csv) | month, size of valid sample, mean, median and sum of absolute percentage returns. Use size as weight. |
| [benchmarks](../data/benchmarks.csv) | period (year), model, n matched forecasts and three losses. QLIKE scores positive variances. Hybrid averages XGBoost and GARCH. |
| [sensitivity](../data/sensitivity.csv) | year, sample, model, n, MAE and RMSE. all is annual, Q1–Q4 are quarterly, omit_peak removes 2–6 March, omit_max removes the largest movement and omit_March removes that month. base and tone_model refer to H1. |
| [comparison](../data/comparison.csv) | 2026 MAE tests against Median22. family, model, n, two-sided DM statistic, raw p and within-family Holm probability. Negative DM favours the model. |
| [months](../data/months.csv) | month, n, total_gain in summed absolute error points for Median22 less XGBoost. |
| [language](../data/language.csv) | year, n, covered nonempty dates and ridge MAEs for price, volume with quiet flag, document and headline. The two tone variants each extend volume. |
| [news_intervals](../data/news_intervals.csv) | 2026 fixed-issue ridge comparison. n, base and added name the forecast pair. block is bootstrap length. gain is a saving in points, gain_pct its relative value. low, high and p_one_sided describe inference. |
| [geopolitical](../data/geopolitical.csv) | Each year and added signal in the restricted cue analysis. covered counts nonempty issues. baseline and extended are MAEs. Other fields follow news_intervals, using five-row blocks. |
| [delays](../data/delays.csv) | year, extra weekday delay, common n, baseline and tone MAEs and gain_pct. The 2025 intersection contains 229 dates versus 234 at the original timing. |
| [destinations](../data/destinations.csv) | market, n, first and last target endpoints, baseline and extended H2 MAEs and relative gain_pct. |
| [lags](../data/lags.csv) | market, extra_weekdays applied only to destination history, n, gain_pct and gain excluding March endpoints. |
| [primary](../data/primary.csv) | market, hypothesis, block, n, low and other counts among covered dates. enough flags support. gain, lo and hi use native units. p is raw, protocol and joint are adjusted probabilities. H3 gain is a difference in savings. |
| [secondary](../data/secondary.csv) | market, model variant, block, n, estimated saving, interval, raw p and across_18 Holm adjustment for secondary mean tests. |
| [kenya](../data/kenya.csv) | quarter, n and USD/KES MAE for the median, ridge, full residual hybrid, own-history hybrid, or a hybrid excluding tone or Brent. |
| [weekly](../data/weekly.csv) | panel, Friday end, horizon in weeks. total is mean off-diagonal row sum. Brent outward, inward and net are points. Five omits NASI, Six includes all six markets. |
| [caps](../data/caps.csv) | Six markets, four weeks ahead. Each row caps each market’s weekly mean absolute moves at its own 95th or 99th percentile in the 104-week window, then refits the VAR. Net equals outward minus inward, in points. The three dates match the matrices in links.csv. |
| [links](../data/links.csv) | end, horizon, source, receiver, percentage share. Includes each diagonal. Sum across sources for a given receiver. |
| [states](../data/states.csv) | Pooled core panel excluding gold. spec is document tone, 95th-percentile cap or headline score. state is lower or higher. pairs, first and last describe qualifying pairs. net is Brent’s score at horizon weeks. |
| [coverage](../data/coverage.csv) | year, dates attempted, readable full dates, retained items, verified dates meeting both clocks. The dates are selected and discontinuous. |
| [oil_check](../data/oil_check.csv) | measure, estimate and document-bootstrap low and high bounds as fractions. The reference is an explicit negative-sentiment event. |

The calendar and edition registers in the stage directories are acquisition metadata or digests. Daily market observations stay private. The 2026 coverage ends at different points by series and cannot be described as a complete calendar year.
