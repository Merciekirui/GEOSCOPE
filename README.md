# GEOSCOPE

**Could yesterday’s news have helped me predict how far oil prices would move today?**

Mercy Chepkorir · Computational finance · 2026

[Explore the dashboard](https://merciekirui.github.io/GEOSCOPE/) · [Read the paper](docs/paper.pdf) · [Read the short version](docs/brief.pdf)

In March, Brent moved **5.43%** on an average trading day, up from **1.73%** in January and February. I counted a fall and a rise of the same size equally. My question was whether the tone of geopolitical news gave me any warning of those large moves.

I tried forecasting the size of the next move twice. Both forecasts used price history and the number of relevant articles. For the second, I added a measure of how positive or negative the coverage was. Across **243 forecasts**, the mean absolute error (MAE) went from **2.13260 to 2.13810** percentage points. That is **0.258% more error**. I found no reliable gain from adding tone.

There’s a limit to what I can say about news. I sampled one batch from the previous day. In a separate check of the archive, I could read **55 full days**, but I couldn’t verify both timing requirements for any of them. [See what the news sample covers](docs/DATA.md).

## What happened in Kenya?

The result I’d check first is the one for the shilling. I used ridge regression to forecast the size of the next USD/KES move, then trained a random forest to predict what ridge missed. Together they cut MAE by **18.29%** compared with ridge alone.

Would I have done better by simply taking the median of the last 22 valid moves? **Yes, in all four quarters of 2026.** Across the same 231 forecasts, the combined model made **12.73% more error** than the median. That changed how I read the first result. I could improve on ridge and still lose to a rule I could calculate in a spreadsheet.

[Switch between Ridge and Median](https://merciekirui.github.io/GEOSCOPE/#kenya) or [check the quarterly figures](data/kenya.csv).

Nairobi shares raised a different question. The weekly model linked much of the March variation in Nairobi to Brent. Could I use an earlier oil move to forecast the next day’s move in the Nairobi All Share Index? Adding Brent **raised MAE by 11.95%** across [113 matched forecasts through June](data/destinations.csv). A link during the same week gives me no guarantee that oil moved first.

## How much does the choice of Friday matter?

![Brent’s net score on all 26 Fridays. The lowest and highest readings both occurred in March.](figures/weekly.png)

I compared how much of the other markets’ forecast errors the model attributed to Brent with how much of Brent’s error it attributed to them. A positive score means the first total was larger. I used six markets and looked four weeks ahead.

The score averaged **9.24 points** in January and February and **12.30** in March. It fell from **15.99 on 6 March** to **4.70 on 13 March**, then reached **17.86 on 27 March**, the highest of all 26 Fridays. Adjacent estimates share 103 of their 104 weeks. A single Friday gives a poor picture of the month.

I also limited each market’s largest moves to its own 95th percentile. The 27 March score fell to **10.56**, and the 26 June score went from **5.47 to −0.06**. Even the direction in June depends on how I treat extreme weeks. [All weekly scores](data/weekly.csv) · [Both caps](data/caps.csv)

## Which oil forecast would I choose?

If I score the average size of the mistakes, ARCH ranked **23rd of 23 in 2024**, **22nd in 2025** and **1st in 2026**. If big misses matter more, GARCH had the lowest root mean squared error in 2026. EWMA led on QLIKE, a loss measure for variance forecasts. I wouldn’t pick a model for next year from one year’s ranking.

| Check the calculation | Source tables |
| --- | --- |
| [How unusual was March?](notebooks/01_Brent.ipynb) | [Daily moves by month](data/brent.csv) |
| [Did the forecasts improve?](notebooks/02_Forecasts.ipynb) | [Price rankings](data/benchmarks.csv), [news errors](data/language.csv), [uncertainty](data/news_intervals.csv) |
| [How did Kenya compare?](notebooks/03_Transmission.ipynb) | [Market shares](data/links.csv), [quarterly errors](data/kenya.csv) |

## Check my results

Download the repository and run these commands from its top folder with Python 3.12. They use the standard library and the published tables. Open `dashboard/index.html` in a browser to explore the same data offline.

```bash
python review.py
python review.py --year 2025 --metric RMSE
python -m unittest discover -s tests -v
python tools/build_dashboard.py --check
```

The [reproduction guide](docs/REPRODUCE.md) distinguishes checks you can run here from model fits that need the original inputs. The [methods](docs/METHODS.md), [research code](research/README.md) and [hosting guide](docs/HOSTING.md) explain how the study and website work.

I used AI assistance for code, analysis and writing. The tests let you check the arithmetic against the tables. They can’t independently label news or establish when an article first became available. This is a retrospective working paper.

## Data and reuse

The [MIT licence](LICENSE) covers the original GEOSCOPE software and its software documentation only. It excludes the paper, brief, research figures, datasets, embedded data and third-party material.

I selected, aligned and transformed Barack Wanjawa’s Nairobi data under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See the [Nairobi releases](data/kenya_sources.csv) and [source inventory](data/sources.csv). Other providers retain their own terms. I’ve left out restricted prices, article text, model weights and individual review records.
