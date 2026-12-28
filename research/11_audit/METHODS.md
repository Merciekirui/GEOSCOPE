# Evidence and methods

## What was independently checked

I compared 276 files across five archived snapshots with the copies used for the calculations. The original files contain restricted observations. It traced the earlier market data and feature inputs, checked the frozen price dates, and compared the benchmark and machine-learning targets and shared forecasts. The original transmission and regime check scripts were also rerun in their respective projects. The replay begins with the matched intermediate tables. It does not re-download or re-estimate every upstream model.

| Evidence | Where to inspect it |
| --- | --- |
| Annual, quarterly, calendar-month and exclusion checks | results/stability.csv and results/months.csv |
| Archived price targets and XGBoost refits | results/price_paths.csv and results/refits.csv |
| 362 recalculated score rows | results/recalculated.csv |
| 2,700 Diebold–Mariano statistics checked on replay | input/bench_dm.csv and input/ml_dm.csv |
| Primary estimates, support, intervals and p-values | results/primary.csv |
| News and destination delays | results/delays.csv and results/destination_delays.csv |
| Alternative model correction and USD/KES comparison | results/secondary.csv and results/kes_quarters.csv |
| Directional shares and net values | input/p9_edges.csv, input/p9_network.csv, input/p10_edges.csv and input/p10_networks.csv |
| Expanded dates and external annotation comparison | results/archive.csv and results/oil_audit.csv |

## Estimation choices

- The Brent target is the absolute simple percentage change from the anchor weekday to the next weekday. Require quotes at both endpoints. For 2024, 2025 and 2026 the price sample sizes were 248, 247 and 243. The final evaluation spans endpoints 5 January to 22 December 2026. Actuals use the frozen evaluation edition. Price features use editions strictly earlier than each anchor. Training labels stop before the monthly fit and use the latest earlier edition. The history contains 621 archived editions. Same-day vintage access is excluded.
- XGBoost was selected on earlier validation losses. Monthly refits use 65 trees, depth 4, learning rate 0.05 and a log-one-plus target. Alternative medians take the last 5, 22 or 66 valid absolute moves, or all available moves. ARCH and GARCH are rescored from stored predictions. A better error in one year does not identify a stable model. The added medians, exclusions, calendar slices and sensitivity checks are exploratory.
- MAE averages absolute errors. RMSE takes the square root of mean squared error. QLIKE uses log(v) + y²/v, with v from the variance forecast or the earlier proxy max(0.0001, π × forecast² / 2). The proxy depends on a distributional assumption. Diebold–Mariano statistics use paired losses, Bartlett long-run variance at 5, 10 and 20 lags, and two-sided normal probabilities. Each source family is corrected by Holm for a given period, clock, loss, reference and lag. This is separate from inference on the sentiment hypotheses.
- H1 compares standardised ridge models with an unpenalised intercept. Add document tone to the latest absolute Brent return, five- and 22-move means, log-one-plus item count and a quiet-issue flag. Use the previous calendar day's 14:00 UTC GDELT batch. A readable batch with no retained matches has zero tone plus the flag. Gaps are excluded. Extra 0, 1, 2 and 5 weekday delays use the same test dates within each year in delays.csv. The common 2025 subset is 229 dates versus 234 original dates with coverage. Excluding March 2026 left MAE 1.9740 without tone and 1.9808 with it, on 221 dates.
- H2 adds the latest available Brent absolute move to each destination regression, controlling for own movement history, dollar movement, news count, quiet flag and tone. Training outcomes must end strictly before the fit date less seven calendar days. Daily changes use next recorded pairs, in percentage points except for US yield changes in basis points. Own-price inputs must precede the allowed cut-off. Extra lags move that cut-off only. Vintage and timing evidence is incomplete outside Brent. H3 compares average H2 savings at or below the training tenth percentile of tone against other covered observations, excluding quiet issues. Each group needs 20 observations. This is a relative low-tone group, not a positive-versus-negative classification.
- Gain is baseline minus augmented absolute loss, with percentage gain scaled by mean baseline loss. In primary.csv the gain and confidence limits use native units. For each block length (5 and 10), draw 5,000 paired circular block samples, seed 2026. Report percentile intervals and a centred one-sided probability with a plus-one adjustment. The original families are H1, five H2 and five H3. The joint sensitivity combines all 11 and assigns a p-value of one to the unavailable slot solely for multiplicity. Secondary results apply Holm across 18 previously computed mean tests per block size. They are model comparisons, not isolated effects of sentiment.
- The rolling six-market and pooled five-market networks have different samples. Net is the sum of other markets’ normalised forecast error variance shares attributed to Brent minus Brent’s shares attributed to them. Rows sum to 100. audit checks these identities and the reported net positions, alongside stored state and fit checks. Horizon and conditioning choices matter. Common drivers and simultaneity preclude a causal interpretation.

## Text and sources

Keep the 55 readable full days separate from the single-issue panel. No window has both verified historical article publication and historical score-ready timestamps. The additional six days are an event sample. Do not treat coverage as continuous.

[CrudeOilNews](https://aclanthology.org/2022.lrec-1.49/) provides an external event reference. Use only the Gold-standard JSON files from [the pinned corpus](https://github.com/meisin/CrudeOilNews-Corpus/tree/9fa4cfc51b00e985e53f909919a9d4907a11ca8b). Define positive reference cases by an asserted, affirmative Negative_sentiment event. Exclude ambiguous-only tags and conflicting duplicates. Deduplicate after normalising case and whitespace. Compare 2,811 of 2,934 sentences with the highest-probability class from [quantised FinBERT](https://huggingface.co/Xenova/finbert). Resample document groups 5,000 times, seed 2026. The original event label is narrower than polarity. No threshold optimisation or project-specific accuracy claim follows.

See sources.csv, [ALFRED](https://alfred.stlouisfed.org/series?seid=DCOILBRENTEU), [GDELT](https://www.gdeltproject.org/data.html) and the [connectedness methodology](https://www.nber.org/papers/w17490). Nairobi history is adapted from Barack Wanjawa’s Mendeley Data releases under CC BY 4.0. See kenya_sources.csv for each version and licence. The project selected, combined and transformed the dated index observations. Availability dates are distinct from observation dates.

## Decision for the next release

Publish the result as a retrospective case study. Log first receipt, publication, model readiness and forecast creation in UTC for a future prospective test. Freeze the model, baseline, sample rules, correction families and evaluation period before viewing new outcomes. Keep human agreement, independent forecasting validation and causal attribution separate.
