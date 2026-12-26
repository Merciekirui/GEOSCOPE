# Presenting GEOSCOPE

Open the [live dashboard](https://merciekirui.github.io/GEOSCOPE/) or the downloaded dashboard and select **Present findings**. Use the arrows to move between views. The prompts below support a five-minute research demonstration. Return each filter to its original setting before discussing the main estimate.

## 1. Oil shock · 40 seconds

“Good morning. My name is Mercy Chepkorir. My project asks whether earlier geopolitical reporting helps forecast the size of tomorrow’s oil move, and how oil risk was linked to other markets in 2026. The absolute daily move in Brent averaged 1.73% before March and 5.43% in March. Look at the median too. It reached 5.37%, so the mean alone is not driving this picture.”

## 2. News · 55 seconds

“Both forecasts had the same price history and the same information about how much reporting appeared. Adding document tone increased average error by 0.258% relative to the model with volume. I also examined a narrower definition of geopolitical reporting.”

Select **Geopolitical cues**. “On 165 of 243 dates, the sampled issue contained a qualifying headline. The headline model reduced error by 0.011% relative to the narrower volume baseline. The uncertainty interval crossed zero. A small change in the average is insufficient evidence of forecasting value.”

## 3. Models · 45 seconds

“ARCH led on average absolute error. When I give large mistakes more weight, GARCH leads instead.” Change MAE to RMSE. “The reference also matters. In a separate audit, a simple 66-move median outperformed the validation-selected XGBoost on 2026 absolute error.”

## 4. Spillovers · 55 seconds

“At four weeks, the model attributed about 16% of gold’s forecast error variance and 10% of Nairobi’s to Brent. The aggregate net score was 17.86 points.” Change the horizon to one week. “Now it is 0.07. The first step uses covariance alone. Longer horizons include lagged dynamics. A shared geopolitical event can move both markets.”

## 5. Markets · 40 seconds

“Nairobi is particularly revealing. Its estimated March link was large, yet adding earlier Brent movements increased daily forecast error by nearly 12%. Joint movement and a useful advance signal answer different questions. The equity sample also ends in June.”

## 6. Kenya · 55 seconds

Select **Ridge** and then **Median**. “In 2026 the ridge and random forest hybrid cut shilling forecast error by 18.29% against ridge alone. The rolling median beat the hybrid in all four quarters of 2026. Against that simpler reference, the hybrid’s error was 12.73% higher. I would keep the median in a new test and time-stamp every signal before forecasting. My main conclusion is that market relationships changed, while the sampled news signal has yet to show a reliable forecasting advantage.”

## Questions to prepare for

**Why use absolute returns?** They are observable on a common daily grid, preserve movement size and allow both directions. They omit intraday variation. A future comparison could use appropriately licensed intraday realised variance.

**How did you guard against leakage?** Archived Brent editions, earlier features, training-only scaling, monthly refits and a seven-day embargo for destination labels. None can prove precise headline publication or processing time. The design remains retrospective.

**Are the 2,700 comparisons independent experiments?** No. Many use overlapping dates, models and loss functions. I separate primary and exploratory families, adjust for multiple testing and report block-length sensitivity.

**Why avoid a single winning model?** Error measures place different costs on mistakes. The 2026 sample was already examined, and performance changed by year. A new period must be reserved before final model selection.

**Did FinBERT fail?** The external reference identifies one type of event. FinBERT classifies financial language. Their disagreement limits what we can infer about physical supply. Two independent readers still need to label our own sample.

**What would support causation?** A defensible source of exogenous oil supply variation, a pre-specified identification strategy and controls for other shocks. Forecast error shares alone do not provide those conditions.

**Was 2025 Q3 unusually quiet?** Yes. The 66 USD/KES quotations in the analysis matched the archived CBK series obtained via Frankfurter. There were 44 distinct rates and four zero moves among 63 matched forecasts. The 22-move median’s MAE was 0.00233 percentage points. Excluding those four zero moves from scoring gave 0.00244 points. This checks the archived values and scoring, but cannot establish how the provider handled unchanged quotes.

**What would you change first?** Log receipt and score readiness in UTC, preregister the chosen loss and comparator, and forecast an untouched period. Keep all results, including days lost to missing data.
