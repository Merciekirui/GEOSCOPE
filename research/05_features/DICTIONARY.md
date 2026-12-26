# Reading the GEOSCOPE feature tables

## Row conventions

The date denotes the anchor, except in news_days and price_visibility where it denotes the source day. A future label uses the absolute percentage change from the anchor to the next reference row. A yield uses the absolute basis-point difference. Changes touching missing or excluded prices are missing. We do not use intraday prices. Missing values are not quiet days or zero returns.

| Results file | Key | Content |
| --- | --- | --- |
| market_features | market, date | Lagged history for each of 12 series or feeds |
| interval_targets | market, date | End date, absolute target, split and boundary flags. Exclude these columns from predictors |
| brent_features | date | Brent grid combining history, cross-market, release, context and news columns |
| market_pairs | date | Direction, covariance, exposure and stress on a common weekday grid |
| supply_risk | date | Risk, tanker counts, weekly US supply and dated dollar control |
| news_days | date | Complete 96-file UTC days only |
| brent_editions | date | Last strictly earlier dated edition, including observation age |
| price_visibility | date | First appearance and subsequent values in the archived edition panel |
| eligibility | date | Separate history, news and target checks for Brent |
| counts | fold | Counts for each time period |
| calendar | month | First anchor, preceding labelled history, strict counts and reasons for abstaining |
| destinations | market, fold | Market coverage with the lagged Brent and dollar comparison. Primary destinations are identified in the protocol |
| coverage | field | First and last non-missing anchors and counts |
| vif | block, feature | Variance inflation diagnostic on development observations only |

## Formulas and timing

**Market history and oil_ fields.** move is 100 times the proportional return. log_or_bp is 100 times the natural log price difference, or 100 times the percentage-point yield change. Nonpositive prices are masked before ratios or logs. An observed negative WTI level still enters the dollar spread. abs1, abs5 and abs22 are the last absolute move and arithmetic means over five and 22 moves. sd5 and sd22 are sample standard deviations of log moves or yield changes. rv5 and rv22 sum their squares. up22 and down22 sum squared positive and negative components, including zero for the opposite sign. These are daily proxies in percentage points squared or basis points squared, without annualisation. draw22 compares the current positive price with the highest of 22 levels, in per cent. surprise_z compares a move with the preceding 22 moves using sample standard deviation. extreme3 marks magnitude at least three such deviations. Zero denominators and incomplete windows remain missing. All columns use the prior grid row. observed_through is a grid date, not a claim of availability.

**pair_ fields.** Both series must have both endpoints on the Brent weekday grid. spread is Brent less WTI in USD per barrel. spread_diff is its first difference, spread_mean5 its five-row average. The suffixes move and abs are lagged, signed and absolute simple changes. cov22 and corr22 require 22 consecutive matched intervals, with sample covariance and Pearson correlation. beta22 divides covariance by Brent variance, yielding a descriptive sensitivity. fx_basket averages INR, EUR, JPY and ZAR returns in units of local currency per USD. stress3 averages the absolute moves of ZAR, JPY and US 10-year yields divided by each series’ prior 22-move absolute mean. This exploratory measure requires all three components. A value above one means above-average movement. No alternative series replaces the S&P 500.

**context_ fields.** Daily risk and shipping refer to two calendar days earlier. GPRD, GPRD_ACT and GPRD_THREAT are the overall daily geopolitical risk, acts and threats indices. risk_z30 compares overall risk with the preceding 30 calendar days. n_tanker and n_total count tracked Hormuz transits. tankers7 averages seven days. traffic_gap_pct is 100 times one minus the ratio of that mean to the preceding non-overlapping 28-day mean. low_traffic marks gaps of at least 50 per cent. Signal loss, composition and route shifts can alter counts. No barrels or causal attribution are inferred. Latest-history values may have been revised.

The dated US supply control uses the most recent issue strictly before the anchor. The most recent reporting week wins when an issue covers two weeks. WCESTUS1 is commercial crude stocks excluding strategic reserves, in thousands of barrels. stock_change is the one-week difference. WCRFPUS2 and WCREXUS2 are crude production and exports in thousands of barrels per day. Observations with issue age above 14 days are masked. The published schedule and original issue URLs are retained in weekly.csv. The usd_ fields use the earlier H.10 as-of ledger, including issuance date and age, separately from the latest-dollar history.

**edition_ fields.** Use archived Brent history through the end of the latest edition dated before the anchor, preserving weekday gaps. last_day identifies the final quote, age is measured in calendar days. released_abs1, released_abs5 and released_abs22 are recalculated inside that edition. These are a sensitivity check and should be used instead of final-vintage oil history for a date-based comparison. Neither version verifies exact intraday delivery.

**news_ fields.** Use the complete UTC day two calendar days before each anchor to avoid including the day still in progress. This convention measures overlap only. The strict design needs a moving 24-hour window before a known local reference. hits counts retained titles, log_count is log(1 + hits), quiet indicates zero candidates on a verified day. hits_10k and negative_10k divide counts by readable titles across languages and multiply by 10,000. negative_share divides negative classifications by all candidates. tone is mean GDELT document tone. finbert is mean positive minus negative probability. dispersion is its sample standard deviation. The largest class probability sets the label. The two diff columns use the previous calendar day. finbert_momentum3, volume_surprise3 and intensity_gap3 subtract the mean of the preceding three calendar days from current polarity, log count and count per 10,000 respectively. No calculation crosses a missing day. The volume measure is a trailing deviation, not a fitted forecast residual.

**Validation.** Development covers 2015–2023. Validation separates 2024 and 2025. The 2026 case is retrospective. Intervals crossing year boundaries from 2023 onwards are purged. The calendar requires label end dates strictly before each monthly origin. A mature label also requires a verified release time. Because the historical Brent reference clock, arrivals, scoring instants and independent labels are unresolved, the strict fields stay closed. Never select predictors by consulting the target or screening outcomes.

Variance inflation factors use auxiliary regressions with an intercept, complete rows per block and development data only. A factor of five flags a review. An exact dependency receives a status instead of a finite number. The directional and volatility blocks are exploratory. A correlation with the outcome is not used to select fields. News-specific multicollinearity cannot be assessed with no complete development news days.
