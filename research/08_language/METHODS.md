# Research design and boundaries

## Original hypothesis and exploratory alternative

H1 asks whether document tone reduces errors in the next complete Brent movement beyond past absolute returns and the amount of reporting. It requires continuously covered rolling 24-hour windows, deduplication before the local cut-off and verified publication, archive arrival and score readiness. We need 252 mature training pairs including 100 dates with news and at least 60 matched evaluation dates. There are only 13 complete UTC dates with readable titles from 2015 to 2023. None meets all the timing requirements. Even if all qualified, 87 further dates with news would be needed for the count threshold alone. Complete calendar days and valid forecast windows differ.

The new experiment uses one fixed batch selected before seeing any new errors. It requires no estimate of the local hour. It tests a narrower question about lagged archive information. We cannot infer that the batch or an NLP score actually reached a historical forecaster before any particular intraday price. All results are retrospective. The original H1, international transmission H2 and sentiment-dependent transmission H3 remain open.

## Calendar and signal construction

For every grid weekday t from 3 January 2022 to 22 December 2026, take the GDELT GKG file stamped 14:00 UTC on the preceding calendar day. A Monday anchor therefore uses Sunday’s issue. Fourteen issues were unlisted. A further file dated 23 March 2023 failed repeatedly and a direct check returned HTTP 404. An unavailable file invalidates the pairing. A successfully read file containing no retained story is an observed empty issue. This is not evidence of zero news throughout the day.

The 1,282 acquired files contain 1,933,563 records, including 1,927,860 readable titles. The prior screen selects titles containing oil, crude, petroleum, Brent, WTI or OPEC and at least one supply or geopolitical term. Exclude several non-petroleum oils. Require English langid confidence of at least 0.90 and retain the earliest match by record order after duplicate-title and canonical-URL checks within each issue. A separate pass deduplicates the three complete dates within each entire day. The exact regular expressions are in acquire/score.py. Syndication, crude steel, corporate names and other false positives remain possible. Within-issue record order does not establish first publication.

- **hits, outlets, log_count, quiet** count screened records and distinct source names, use log(1 + hits) and mark verified file presence without a match. Missing files have missing counts. A genuinely neutral title has a positive count.
- **tone** averages the first GKG tone field for the retained documents. **finbert** averages positive minus negative probability for their English titles. A higher score means more positive financial language. Neither is a direction-of-supply label. The scores use different scales.
- **negatives, negative_share, dispersion, uncertainty** give the number and fraction classified negative, the sample standard deviation of signed title scores and mean three-class entropy divided by log(3). A singleton has no sample dispersion. Entropy is classification uncertainty.
- **tone_momentum, finbert_momentum** subtract the mean of at least three measured scores in the preceding five scheduled observations. **volume_surprise** subtracts the trailing mean of log count across the prior twenty scheduled observations, requiring fifteen. These diagnostics are excluded from fitting.
- **geopolitical, threat_cue, action_cue, supply_pressure, relief_cue, shipping, producer_policy, mixed_cue** count overlapping title cues. Mixed means pressure and relief terms in the same title. The rules do not resolve negation, identify an actual physical loss or distinguish statements from implementation. Daily GPR threat and act indices are separate contextual series.
- For every monthly fit, the bottom tenth of training document tone on nonempty issues defines a descriptive negative-tail flag, including ties. The flag is excluded from H1.

## Matched forecasting

The target is 100 times the absolute simple Brent spot return from t to the next grid weekday. It is a daily volatility proxy. We use no forward fill. No return crosses a missing weekday observation. The last available price pair comes from the latest ALFRED edition dated strictly before t. Its lag can exceed one day. Calendar dates approximate availability. The price feature names abs1, mean5 and mean22 represent the latest absolute movement and the last five and 22 valid absolute returns averaged separately.

Refit on the first weekday of every month using expanding historical pairs from 2022. Rebuild outcomes from the edition available strictly before that refit. A historical feature row retains its own historical edition. Cross-stage pairs are excluded. The first fit had 486 mature pairs with 415 nonempty sampled issues. This suffices for the exploratory data counts only. Under the fixed-issue design 248 dates in 2024, 234 in 2025 and 243 in 2026 were matched. Thirteen 2025 benchmarks lost their matching news file. All four models use identical dates within each comparison.

The primary exploratory estimator is ridge with slope penalty 1, an unpenalised intercept and training-only standardisation. The secondary estimator is a random forest with 300 trees, minimum leaf size ten and seed 2026. Both target untransformed absolute percentage returns and truncate negative forecasts at zero. The machine learning log-target learners are separate experiments. No learner, time of day or penalty was selected by looking at these errors.

Model 1 uses prices alone. Model 2 adds log count and an empty-issue flag. Model 3 adds only document tone to model 2. Model 4 adds only FinBERT to model 2. In the fitted matrices alone, empty issues receive zero tone alongside the explicit flag. Both series remain missing in the raw summaries on empty issues.

## Uncertainty and sensitivity

MAE and RMSE measure errors in percentage points. The daily paired gain equals absolute baseline error less absolute extended error. Positive means improvement. The percentage gain divides mean gain by baseline MAE and multiplies by 100. For each model pair use circular blocks of five consecutive scored dates, with ten as a sensitivity, 5,000 resamples and seed 2026. Report percentile 95% intervals and one-sided centred p-values with a plus-one correction. The intervals are pointwise. Repeated comparisons, regime shifts and dependence still limit inference.

Delay 1 uses the issue assigned to the preceding scheduled weekday, leaving the price rule intact. The matched_delay period compares the 2026 intersection. The reported 2026 sample is identical for both timings. Other checks remove March or restrict evaluation to nonempty issues. Two post-hoc diagnoses repeat ridge after keeping only geopolitical matches or only ordered publisher tags. Each recalculates volume, emptiness and tone on that subset. A plausible tag does not establish verified availability. All checks remain exploratory.
