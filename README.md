# GEOSCOPE

![GEOSCOPE, oil risk and the price of news. Monthly mean absolute Brent movement reached 5.43% in March.](figures/GEOSCOPE.png)

**Geopolitical news, crude oil volatility and financial market spillovers during the 2026 oil supply shock**

Mercy Chepkorir · Independent computational finance research · 26 December 2026

[Working paper](docs/paper.pdf) · [Executive brief](docs/brief.pdf) · [Open the interactive dashboard](https://merciekirui.github.io/GEOSCOPE/) · [Reproduction guide](docs/REPRODUCE.md) · [Defence notes](docs/DEFENCE.md)

> To what extent can geopolitical news sentiment improve the prediction of crude oil price volatility, and how did oil market volatility propagate across global financial markets during the 2026 oil supply shock?

Brent’s average absolute daily return rose from 1.73% in January and February to 5.43% in March. The largest March shares of forecast error variance attributed to Brent in the six-market model were in gold and Nairobi equities. Earlier news tone provided little additional forecasting value.

### A Kenyan result worth checking

In 2026, the USD/KES model combined ridge regression with a random forest fitted to its residuals. It reduced mean absolute error (MAE) by **18.29%** relative to ridge alone on the same inputs. The rolling median of 22 previous valid moves beat the hybrid in **all four quarters of 2026**. Across 231 matched forecasts, the hybrid’s MAE was 12.73% higher than the median’s.

The quarterly pattern changed across years. The hybrid beat the median in 2024 Q3 and 2025 Q1. The separate Brent price hybrid averages XGBoost and GARCH forecasts.

In the [Kenya view](https://merciekirui.github.io/GEOSCOPE/#kenya), select **Ridge**, then switch to **Median**. The [Kenya notebook](notebooks/03_Transmission.ipynb) reconstructs the comparison from the quarterly results.

## What the evidence supports

Percentage changes in MAE are relative to each reference forecast. For example, adding document tone increased MAE from 2.13260 to 2.13810 percentage points. That difference of 0.00550 percentage points is a **0.258% relative increase**.

| Experiment | 2026 evidence | Interpretation |
| --- | --- | --- |
| Add document tone to price history and news volume | MAE increased by 0.258% across 243 forecasts | No reliable improvement |
| Require an explicit geopolitical cue | Headline FinBERT reduced MAE by 0.011% relative to the screened volume model | Exploratory interval includes zero |
| Compare 23 price rules | ARCH led on MAE, GARCH on RMSE and EWMA on QLIKE | The loss function changes the ranking |
| Attribute variance across markets | Four-week Brent net score rose from 8.39 to 17.86 points between 27 February and 27 March | Descriptive, horizon-dependent association |
| Add Brent to USD/KES forecasts | No significant improvement (adjusted p = 0.777) | MAE fell by 1.81% relative to the baseline at the original timing |
| Add Brent to Nairobi equity forecasts | MAE rose 11.95% on 113 pairs to 30 June | A large weekly link did not imply a useful daily signal |

**Research status.** This is a retrospective working paper. The daily experiment samples one previous-day news batch. None of the 55 readable full days met both historical timing requirements. Project-specific independent annotation and prospective validation remain open.

## Run the public analysis

Clone or download this repository and open its root folder. The commands below use Python 3.12 and the standard library to check the published tables, reproduce summary calculations and verify the dashboard offline.

Model training, text classification, notebook execution and PDF rendering have separate dependencies. Refitting the research models also requires authorised inputs. See the [reproduction guide](docs/REPRODUCE.md) for the scope of each step.

```bash
python review.py
python review.py --year 2025 --metric RMSE
python -m unittest discover -s tests -v
python tools/build_dashboard.py --check
```

For offline use, open **dashboard/index.html** in a browser after downloading the repository. Select **Present findings** to follow six research views. Use the arrow keys or next button. Each view exports the selected table. GitHub’s source viewer displays HTML code.

## Explore the study

| Question | Notebook | Evidence |
| --- | --- | --- |
| How unusual was March? | [01 · Brent](notebooks/01_Brent.ipynb) | [Monthly movements](data/brent.csv) |
| Do forecast gains survive alternative tests? | [02 · Forecasts](notebooks/02_Forecasts.ipynb) | [Price forecasts](data/benchmarks.csv), [news comparisons](data/news_intervals.csv), [geopolitical subset](data/geopolitical.csv) |
| How did the relationships change? | [03 · Transmission](notebooks/03_Transmission.ipynb) | [Network shares](data/links.csv), [Kenyan comparison](data/kenya.csv) |

![Gold and Nairobi shares rose in March. The US equity share fell.](figures/03_Transmission.png)

The [methods](docs/METHODS.md) describe the models and inference. The [data dictionary](docs/DATA.md) records sampling, units, sources and coverage. The [research directory](research/README.md) retains the Python methods from protocol to verification. The [public module](src/geoscope/__init__.py) reproduces summary arithmetic from aggregated outputs.

## Dashboard hosting

The [deployment guide](docs/HOSTING.md) explains how to package the three web files and run the optional GitHub Pages workflow. The offline dashboard works without a server. The research data needed for its charts are embedded in the HTML.

## Access and attribution

The public checks use aggregated research estimates. Private snapshots, price feeds, article text, model weights, blind reviews and daily index results are excluded. Exact model refits require authorised inputs. The [source inventory](data/sources.csv) and [Nairobi release register](data/kenya_sources.csv) preserve provider links. Barack Wanjawa’s Nairobi data were selected, harmonised and transformed under CC BY 4.0. Rights in other source material remain with the respective providers.

**Suggested citation** · [Software citation](CITATION.cff)

Chepkorir, M. (2026). *GEOSCOPE: Geopolitical news, crude oil volatility and financial market spillovers during the 2026 oil supply shock*. Independent working paper, 26 December.
