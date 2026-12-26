# GEOSCOPE | Machine learning for Brent volatility

Mercy Chepkorir · Independent computational finance research · Phase 7 · 25 December 2026

> To what extent can geopolitical news sentiment improve the prediction of crude oil price volatility, and how did oil market volatility propagate across global financial markets during the 2026 oil supply shock?

This stage asks how far a forecast can get with prices alone. Twelve learners and an equal-weight hybrid compete with five econometric benchmarks on the same 738 historical intervals. The experiment uses archived price releases for training and prediction. Open [the portfolio comparison](../../notebooks/02_Forecasts.ipynb) to inspect the results, [methods](METHODS.md) for the model specifications and [news coverage](NEWS.md) for the separate archive audit.

## The main result

XGBoost recorded the lowest average absolute error among the candidates in 2024 and 2025. Its 2026 forecast beat the rolling median in eight of twelve months, including the partial December sample. Its 2.8% reduction in average error was statistically inconclusive. Extra Trees led the machine learning models in 2026, while Phase 6 ARCH still had the lowest overall mean absolute error (MAE). No new learner beat the median at the 5% level after adjustment for 13 comparisons.

| Model | Validation MAE | 2026 MAE | 2026 RMSE |
|---|---:|---:|---:|
| Rolling median | 0.871 | 2.224 | 3.227 |
| ARCH | 1.260 | 2.108 | 3.146 |
| GARCH | 0.972 | 2.182 | 3.080 |
| XGBoost | 0.843 | 2.161 | 3.216 |
| Extra Trees | 0.848 | 2.122 | 3.202 |
| XGBoost + GARCH | 0.892 | 2.135 | 3.113 |

Units are percentage points. Forecasts target the size of a daily move, regardless of sign. The 2026 sample ends on 22 December and is retrospective. Selecting Extra Trees after viewing that year would make the result less informative for a future comparison. Keep the median as the simple reference and XGBoost as the learner selected on validation. No price-only model can establish what geopolitical sentiment adds.

## Reproduce the study

Use Python 3.12 on Linux in a clean virtual environment. The CPU build is sufficient. Keep assertions enabled. Run commands in the extracted GEOSCOPE directory. For CPU-only PyTorch, install torch 2.8.0 from its CPU wheel index first if appropriate for your environment.

```bash
python -m pip install -r requirements.txt
python src/check.py --unit
```

**Public code edition only.** The optional acquisition step needs curl and internet access. It downloads 621 public ALFRED editions into tmp, checks the compressed history against every dated file and rebuilds the labels. The second step computes the Phase 6 benchmarks. It can take several minutes. The source files are pinned by hash. Investigate any mismatch before proceeding. Never overwrite an existing input folder.

```bash
python acquire/from_public.py
python acquire/reference.py
```

**Private edition.** Skip both acquisition steps. The supplied inputs include all price history, edition changes, targets, earlier forecasts and news extracts needed for offline replication. To verify the archived results directly, run `python src/check.py results`. Keep the entire private edition outside the public repository.

**Both editions.** Choose a fresh directory for each run. The experiment writes the validation selection before predicting the 2026 sample. Explain reproduces the XGBoost fits. CatBoost explanations are generated during the original fits.

```bash
python src/experiment.py reproduction
python src/explain.py reproduction
python src/check.py reproduction
```

The optional private coverage audit runs with `python src/news.py reproduction`. Open Review.ipynb in Jupyter with pandas, NumPy and matplotlib installed. It reads results first and falls back to reproduction. The private edition contains executed outputs. The code edition contains the same cells without outputs.

## Where to look

- **selection.json, tuning.csv and validation_paths.csv** record the validation choice, each candidate and each date. The OLS setting of zero is a label for the single unpenalised fit.
- **fits.csv, design.csv and predictions.csv** record training boundaries, feature histories, original benchmarks, matched targets and all price-only predictions. The suffix _v identifies a Phase 6 forecast variance. All five reference series come from the archived-edition comparison.
- **scores.csv and monthly_mae.csv** provide period and month comparisons. The scores table includes the 22-observation disruption window and two sensitivity samples.
- **dm.csv and bootstrap.csv** give paired tests and uncertainty intervals. Negative DM loss differences and positive bootstrap gains favour the learner.
- **importance.csv and catboost_shap.csv** explain CatBoost. **xgboost_importance.csv and xgboost_shap.csv** explain XGBoost, added after it led validation. No setting changed during this analysis.
- **coverage.csv** combines five new news dates with the Phase 6 daily summaries.

## Verification

Two complete runs on the research machine reproduced the 15 analytical files byte for byte. Separately, rebuilding the price inputs from cached, hash-checked public editions recovered the same prices, editions, changes and target values. The public benchmark-generation script reuses the Phase 6 model. The recorded runs used the frozen Phase 6 forecasts. Results may vary slightly with processor or library differences.

The checks reconstruct training availability, compare all matched targets and reference medians, recompute principal errors and test the 5 March 2026 anchor after changing all observed prices from that date forward. All 12 learners retained their forecasts. A single perturbation test cannot rule out every timing error. Publication dates also cannot certify intraday access.
