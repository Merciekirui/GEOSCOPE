# Design and interpretation

## Observation clock

Following the [EIA chronology](https://www.eia.gov/todayinenergy/detail.php?id=67424), the case periods are 1 January to 27 February, 28 February to 31 March, and 1 April onwards. Assign a daily move by its end date. Measure its size as 100 times the absolute simple price change relative to the preceding price. For the Treasury use 100 times the absolute change in the percentage yield, in basis points. This proxy omits intraday variation.

Use adjacent source-grid dates only. Weekday grids apply to oil, foreign exchange, the S&P 500 and gold. Treasury dates and observed Nairobi sessions follow their supplied grids. Missing quotes on the grid break the return. Omitted sessions may remain undetected on observed grids. Daily correlations require matching start and end dates. The means use all available moves per series. Differing local reference times remain a limitation.

## Weekly system

Average daily sizes within each Friday-labelled week. Each node must have a valid movement in each of 104 consecutive weeks, and the Friday cannot exceed its source coverage. Record cells with just one observation as thin. The three six-market snapshots have zero, zero and one thin cells respectively. Never bridge a missing week. Of 255 candidate panel-weeks, 180 passed, with the remaining 75 beyond the long Nairobi history. Rolling correlations use 26, 52 or 104 consecutive weekly means. They are descriptive Pearson correlations.

| Panel | Members | Eligible 2026 Fridays |
| --- | --- | --- |
| Six | Brent, S&P 500, NASI, USD/KES, US 10-year yield, gold | 26 through 26 June |
| Five | Six excluding NASI | 51 through 18 December |
| FX | Brent, USD/KES, US yield, rand, rupee, euro, yen, WTI | 51 through 18 December |
| Nairobi | Brent, NASI, USD/KES, US yield | 26 through 26 June |
| ExGold | Six excluding gold | 26 through 26 June |

For each window standardise each series, fit a VAR(1) with an intercept by least squares, and reject singular, constant or unstable fits. Let A denote the slope matrix and S the residual covariance. For receiver i and source j, sum the squared (i,j) elements of A^h S for h from 0 to H minus one, dividing by S[j,j]. Normalise each row to 100. The forecast variance denominator is common within each row and cancels. These generalised shares allow correlated innovations. See [Pesaran and Shin](https://doi.org/10.1016/S0165-1765(97)00214-0) and [Diebold and Yilmaz](https://www.nber.org/papers/w17490).

Brent outward sums its column excluding the diagonal. Inward sums its row excluding the diagonal. Net subtracts inward from outward. These sums are in points and a column sum can exceed 100. System connectedness is the mean off-diagonal row sum. H = 4 weeks is the main specification. H = 1 uses contemporaneous covariance alone. H = 8 adds longer dynamics. In caps.csv each series is clipped separately at its own within-window 95th or 99th percentile before re-estimation. A one-lag conditional Granger test asks if the source's lagged coefficient is zero. Two-sided normal tests use Bartlett HAC errors with four lags and a finite-sample scale correction. Holm adjusts all off-diagonal links within a panel and milestone, with no correction across dates or panels. This is an exploratory diagnostic. A same-week common shock, model instability or omitted markets can all affect shares. The windows ending 27 February and 27 March have 100 weeks in common.

## Matched daily experiment

The original hypotheses require historical publication and score-ready instants and continuous 24-hour coverage. No sampled issue qualifies. This separate experiment reuses language's previous-calendar-day 14:00 UTC file at each weekday anchor, including Sunday files for Mondays. Of 1,297 anchors from 3 January 2022 to 22 December 2026, 1,282 have usable issues. Exclude gaps. Set quiet = 1 and model tone = 0 only for a valid file without matches. No newly added full day alters this sample.

Forecast the move from the anchor to the next source-grid reference. The base contains the destination’s latest absolute move, means over five and 22 valid moves, log(1 + count), quiet flag, mean GKG document tone and the broad US dollar absolute move. The extended model adds only the latest available Brent absolute move. Reverse fits instead predict Brent and add the other market. Each direction has its own eligible targets. Require target end within both sources’ coverage. The earlier observation lookup carries the last valid feature only. No price or target is filled. The timing ledger reports ages in calendar days.

Each anchor uses Brent and dollar editions dated strictly earlier. The dollar series uses the last adjacent weekday pair in each vintage. This differs from the older last-two-quotes convention around 1 January and 26 November 2026. The 12 August H.10 reissue repeats the same 7 August value. All other market histories use strictly earlier observation dates from retrospective feeds. Those dates cannot establish when the prices were available, especially for the Wanjawa annual files.

Refit on the first weekday of each month from 2024 using expanding data from 2022. Use Brent training labels from the latest edition before refit. For other targets require the label date to precede the fit date by more than seven calendar days, a heuristic embargo. A gap can be longer than the embargo. Exclude cross-year targets at the 2023/24 and later boundaries. Require 252 mature pairs and 100 nonempty issues. Gold first qualifies in February 2025. The years 2024 and 2025 are diagnostics and 2026 is retrospective. The fixed ridge objective is residual sum of squares plus squared slopes, with centred training inputs divided by population standard deviation. The intercept is unpenalised. Clip predictions at zero.

H2 daily gain is absolute base error less absolute extended error. Relative gain is 100 × (1 − extended MAE / baseline MAE). H3 subtracts the mean gain on other covered days from the mean gain on bottom-decile days, with ties at each training threshold included. Exclude quiet files from H3. Require 60 H2 scores or 20 in each H3 group. The estimates remain visible when support fails, with inference blank. The H3 limits refer to the precision of a group difference. H3 does not test the standalone forecasting value of tone.

The 95% percentile intervals use 5,000 paired circular block draws, lengths five and ten scored rows, seed 2026. The one-sided centred p-value counts resampled estimates minus the observed estimate at least as large as the observed gain, with a plus-one correction. Draws with an empty H3 group are ineligible. Apply Holm separately across five destinations for each test, year, direction and block length, reserving missing slots at p = 1. Positive gain and adjusted p below 0.05 are both required. Inference is conditional on fitted forecasts and gaps compress calendar time.

Lag sensitivities refit with the first or fifth older valid source movement. Exclusions rescore existing forecasts without March or without the week ending 6 March, which had the largest weekly average absolute Brent move. They do not retrain the models. No alternative is promoted after observing results. The weekly model and the daily tests answer different questions.
