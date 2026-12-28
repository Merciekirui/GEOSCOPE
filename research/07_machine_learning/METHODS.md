# What the forecast measures

The first question is how much a financial model can anticipate without reading the news. A forecast of 2 means a daily move of 2% in either direction. The target is 100 times the absolute simple change in the Brent spot price between an anchor weekday and the next grid weekday. It is a daily proxy for volatility. It cannot measure intraday variation, identify a supply shock or establish international transmission.

## Building each information set

The price file is the benchmark EIA Brent spot series in US dollars per barrel, acquired via FRED. The first observation is 2 January 2015. The latest interval ends 22 December 2026. The archive contains the 621 dated ALFRED editions from 7 January 2015 to 23 December 2026 in the frozen catalogue. The public reconstruction uses the final edition for the grid. For each earlier edition, truncate the grid at its last quote and apply the replacements for that edition. A blank replacement marks an observation absent in that edition. There were 175 date-and-edition differences affecting 52 distinct observation dates. They can include repeated differences and provisional holiday values.

1. For each anchor, load the latest edition dated strictly before that day. Calculate simple returns only for adjacent weekdays with both prices present. A Friday to Monday move is one interval. The price dated on the anchor itself stays out of the forecast. No fill is used.
2. On the first weekday of each month, rebuild eligible training outcomes from the edition dated strictly before the refit. Every historical feature row retains its own earlier edition. Training labels can change when provisional observations are revised. Cross-boundary pairs are purged at the 2023, 2024 and 2025 year ends. At least 66 valid past movements are required for features and 252 mature pairs for a fit.
3. Refit from scratch, update the feature row with each new eligible edition and predict each held-out interval. Evaluation is limited to the 738 matched benchmark dates with observable targets. Later months can train on earlier 2026 moves as they become visible. In the notebook, monthly scores use the target endpoint. Model fits use the anchor month.
4. The archive date is a conservative proxy for price availability on this feed. It cannot establish intraday publication or ingestion time. Weekdays approximate trading sessions. Several anchors can use the same weekly release, so the intervals are dependent. The overnight change in the anchor itself is unknown at prediction time.

## Model inputs

The design file has one row per eligible weekday, including dates without a final target. It keeps the forecast date, endpoint, edition, last valid return date, the predictors below and 22 lagged percentage returns in oldest-first order. No news, imputation, interpolated prices or future observations enter these features.

| Variables | Meaning |
|---|---|
| abs1, mean5, mean22, mean66 | Most recent absolute movement and means of the last 5, 22 or 66 valid absolute movements |
| median22, sd22 | Median of absolute returns and sample standard deviation of signed returns, each over 22 moves |
| ewma | Square root of exponentially weighted squared returns, initialised with 22 moves and a decay factor of 0.94 |
| down22, peak22 | Square root of the mean squared negative part of 22 returns, and the largest absolute move |
| return1, return5, return22 | Latest signed return and compounded returns over 5 and 22 valid movements. They omit unobserved intervals |
| draw22 | Latest available quote relative to the highest of the last 22 non-missing quotes, in per cent |
| age, horizon | Calendar days since the latest usable return at the anchor, and weekday steps from that return to the target endpoint |
| r22 to r01 | Sequence of 22 valid signed returns ending with the most recent |

## Model fitting

All learners estimate log(1 + absolute percentage change). The inverse transformation is exp(prediction) minus one, floored at zero. This reduces the influence of extreme movements and can understate the arithmetic mean. The objective under training differs from the MAE selection rule. Each tabular model uses the same 15 inputs. The standardisation mean and standard deviation are fitted on that month’s training data. No hold-out labels enter preprocessing.

| Learner | Fixed choices and validation candidates |
|---|---|
| Ordinary least squares | Intercept and all inputs |
| Ridge | Penalty 1 or 100 |
| Lasso and Elastic Net | Penalty 0.002 or 0.02, Elastic Net L1 ratio 0.5 |
| Support vector regression | Radial basis kernel, C of 0.25 or 1, epsilon 0.1 |
| Random Forest and Extra Trees | 60 trees, 70% feature fraction, minimum leaf of 10 or 40 cases |
| XGBoost, LightGBM and CatBoost | 65 iterations, rate 0.05 and depth 2 or 4. See src/learn.py for library-specific parameters |
| LSTM and GRU | Six hidden units, one layer, Adam at 0.015 for eight epochs, batch size 128, gradient norm cap 1 |
| Hybrid | Equal weights on the validation-leading learner and the frozen benchmark GARCH forecast, on the original percentage scale |

The recurrent models take 22 signed returns transformed with inverse hyperbolic sine, alongside log(1 + absolute return) at each step. A linear output head receives the final hidden state and the standardised age and horizon. The LSTM has 249 trainable parameters and the GRU has 189. Training shuffles only inside the historical fit. Both use seed 2026. Repeated windows, a single seed and a small effective sample restrict the conclusions that can be drawn from them.

## Selection and comparison

The 21 specifications produce 495 validation predictions each. Pool daily absolute errors over 2024 and 2025, retain each family’s best setting and identify the leading individual learner. Resolve exact ties by grid order. Save the choices before estimating the 2026 cases. The validation scores are selection scores. The 2026 sample was already explored in earlier phases and is retrospective.

MAE averages absolute errors in percentage points. RMSE gives more weight to large misses. QLIKE averages log(v) + actual squared movement / v. For machine learners v is the square of the point forecast multiplied by pi/2, with a floor of 0.0001. This Gaussian absolute-mean conversion is approximate, particularly with a log-transformed target. It does not turn the forecasts into direct variance estimates. The five reference models retain their benchmark variance conventions. Use MAE as the primary criterion.

Compare each of the 13 forecasts with Median22, ARCH and GARCH separately. The Diebold–Mariano statistic uses the mean paired loss difference divided by a Bartlett long-run standard error over 10 scored lags, with five and 20 as checks. The normal test is two-sided. Holm correction covers 13 learners within each reference, period, loss and lag choice. It does not cover all panels together. A negative delta favours the learner. Squared error supplies the RMSE comparison. The 2026 MAE gain intervals use circular blocks of five or ten dates, 5,000 resamples and seed 2026. Positive gains favour the learner. These percentile intervals are unadjusted. Short regimes and prior model selection limit inference.

The disruption dates cover endpoints from 28 February to 31 March 2026. The before and later groups use the remaining dates in that year. The complete22 subset uses benchmark’s uninterrupted 22 prior returns under the earlier-quote screen to select dates. Forecasts still use archived releases. Neither sensitivity changes fitting.

## Interpretation and sources

Tree SHAP values add to the base prediction on the fitted log scale before clipping. The importance share divides each mean absolute contribution by the sum of those means. It measures how the fitted model used a feature, without assigning causality. Correlated predictors can share importance. Separate explanations are available for CatBoost and XGBoost. The latter was added after model selection.

[Brent spot series](https://fred.stlouisfed.org/series/DCOILBRENTEU) · [ALFRED vintage dates](https://alfred.stlouisfed.org/series/downloaddata?seid=DCOILBRENTEU) · [Tree SHAP values](https://catboost.ai/docs/en/concepts/shap-values) · [XGBoost contributions](https://xgboost.readthedocs.io/en/stable/python/python_api.html) · [Diebold and Mariano](https://doi.org/10.1080/07350015.1995.10524599) · [EIA chronology](https://www.eia.gov/todayinenergy/detail.php?id=67424)
