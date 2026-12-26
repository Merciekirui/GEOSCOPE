# GEOSCOPE | Forecasting daily Brent volatility

Mercy Chepkorir · Independent computational finance research · Phase 6 · 25 December 2026

> To what extent can geopolitical news sentiment improve the prediction of crude oil price volatility, and how did oil market volatility propagate across global financial markets during the 2026 oil supply shock?

This experiment establishes how well prices alone anticipate the size of the next Brent move. It also asks what changes when a forecast must wait for the dated ALFRED release. The project’s news and cross-market hypotheses remain open.

## What happened

Using the latest archived edition dated before each anchor, the median of 22 absolute returns had the lowest validation MAE at 0.871 percentage points across 495 dates in 2024 and 2025. ARCH(1) led the 243 observations in 2026 through 22 December. Its error of 2.108 points was 5.2% lower than the median model’s 2.224 points. The two-sided Diebold–Mariano p-value changed from 0.019 to 0.151 after Holm adjustment across the nine alternatives. The median remains the reference.

| Forecast using archive dates | 2024–25 MAE | 2026 MAE | 2026 RMSE | 2026 QLIKE |
|---|---:|---:|---:|---:|
| Median of 22 | 0.871 | 2.224 | 3.227 | 4.637 |
| ARCH | 1.260 | 2.108 | 3.146 | 4.496 |
| HAR-style | 0.932 | 2.157 | 3.097 | 4.308 |
| GARCH | 0.972 | 2.182 | 3.080 | 4.169 |
| EWMA | 0.910 | 2.266 | 3.089 | 4.166 |

The largest change in predictability came during the disruption window. The median forecast averaged 1.63% against an average absolute move of 5.43% over 22 observations. We cannot attribute the gap to sentiment from this test. The 2026 comparison is retrospective. See [methods and interpretation](METHODS.md) and [news coverage](NEWS.md).

## Run the price study

Use Python 3.12 in a clean virtual environment. Run from this directory. Keep assertions enabled. The public source package contains code, documentation and reference file hashes. The separate private copy includes inputs and all ten output tables. Keep the private edition outside a public repository.

```bash
python -m pip install -r requirements.txt
python src/check.py --unit
```

**Source package only.** The following optional step downloads 164 historical DCOILBRENTEU editions using curl. It checks their SHA-256 hashes, derives the price history and reconstructs the Phase 5 labels. It refuses to overwrite an input folder. If a source changes, inspect it before accepting any new results. The price study needs no news files.

```bash
python acquire/from_public.py
```

**Both editions.** Use a new output path for each run. The checks validate labels, matched dates, the median reference, annual errors, conditional variance recursions and a future-price perturbation. A single BLAS thread is recommended. Minor numerical differences may arise across platforms.

```bash
python src/model.py reproduction
python src/diagnostics.py reproduction
python src/check.py reproduction
```

**Private edition only.** Start with results/scores.csv. Filter clock to archive and period to validation or 2026. The full forecast record, including the last visible date, fitted through date and edition used, is in results/forecasts.csv. Run the following after the preceding reproduction commands to rebuild the two news summaries and check all ten saved tables.

```bash
python src/news.py reproduction
python src/check.py results reproduction
```

The frozen evaluation used the earlier project history and compared the outcomes with the public reconstruction. Two full runs produced identical forecast, fit, comparison and stress files on the research machine. The source reconstruction matched the four analytical inputs, including the two historical Christmas observations. Exact data release times still require independent verification.

## Next experiment

First obtain enough time-stamped development dates for the news comparison. Hold the dates, news volume, quiet-day flag and lagged absolute-return features constant, then add document tone. Headline polarity is a secondary comparison. The median and GARCH models provide context. Neither replaces the paired volume-controlled baseline. Test international and Kenyan spillovers separately using verified destination cut-offs.
