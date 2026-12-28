# Mathematical methods

## Forecast clock

For weekday anchor $t$, use the latest Brent release with edition date strictly before $t$. Require a usable quote at both target endpoints. Reconstruct training outcomes from the last edition before the monthly fit and keep each historical feature row on its own earlier clock. The supervised target and the Treasury alternative are

$$y_{t+1}=100|P_{t+1}/P_t-1|,\qquad y^{yield}_{t+1}=100|i_{t+1}-i_t|.$$

The yield is in percentage units. On observed-session grids the next index is the next recorded session. The lag between the last usable quote and anchor may exceed one weekday. The target itself remains one adjacent interval.

## Models

The reference median uses the last 22 valid absolute returns. The one-step GARCH variance recursion is

$$v_t=\omega+\alpha r_{t-1}^2+\beta v_{t-1}.$$

The zero-mean Gaussian conversion to an expected absolute movement is $\sqrt{2v_t/\pi}$. Over longer release gaps this is an approximation. The [econometric implementation](../research/06_econometrics/METHODS.md) gives the other recursions and projections. The [machine learning protocol](../research/07_machine_learning/METHODS.md) details training-only scaling, parameter choices and model selection. The price hybrid is an equal-weight combination of XGBoost and GARCH.

The ridge models minimise the objective below with training-standardised inputs, unit penalty, unpenalised intercept and a non-negative prediction floor.

$$\min_{a,b}\sum_{t\in T}(y_{t+1}-a-x_t^\top b)^2+\Vert b\Vert_2^2.$$

H1 adds mean document tone to previous absolute moves (last, five- and 22-move means), log count plus one computed as $\log(1+n)$, and a quiet-file flag. The alternative headline score averages the positive probability less the negative probability. H2 controls for destination history, count, quiet flag, document tone and dollar movement, then adds the latest available absolute Brent movement. Training labels for non-Brent targets must precede the monthly fit by more than seven days.

H3 contrasts the H2 saving on dates in the training-defined bottom tenth of covered tone with the other covered dates. Threshold models interact low tone with oil movement. The destination hybrid adds random-forest predictions of ridge residuals. It differs from the price hybrid. See [regimes](../research/10_regimes/METHODS.md) for grouped systems, thresholds and the Markov filter.

## Loss and uncertainty

$$\mathrm{MAE}=n^{-1}\sum|y-\hat y|,\quad \mathrm{RMSE}=\sqrt{n^{-1}\sum(y-\hat y)^2},\quad \mathrm{QLIKE}=n^{-1}\sum(\log v+y^2/v).$$

Where a direct variance is unavailable the scoring convention uses $v=\max(10^{-4},\pi\hat y^2/2)$. For MAE comparisons let $d_t=|y_t-\hat y_{0,t}|-|y_t-\hat y_{1,t}|$. Percentage gain equals $100\bar d / \mathrm{MAE}_0$. Contrast estimates use differences in group means of $d_t$.

Use 5,000 circular block draws of five and ten scored rows, seed 2026. Recompute the contrast on each resample. Reject undefined draws for a contrast. Percentile bounds are 2.5% and 97.5%. The one-sided probability counts centred draws at least as large as the observation, adding one to numerator and denominator. Holm adjustment applies the sorted running maximum of $(m-j+1)p_{(j)}$, capped at one. Unsupported slots enter at one then return to missing. Minimum counts are 60 for means and 20 per group for contrasts.

Price-only Diebold–Mariano comparisons use model loss less reference loss, so a negative statistic favours the model. The standard error uses Bartlett weights at ten lags, with five and twenty as checks. The normal probabilities are two-sided. The groupings are documented in [the audit](../research/11_audit/METHODS.md).

## Network construction

Average absolute moves in each Friday-labelled week. Standardise each window of 104 consecutive complete weeks. Fit $x_t=c+A x_{t-1}+u_t$ by least squares, with residual covariance $S$. Reject unstable or singular fits. For receiving market $i$, source $j$ and horizon $H$ use the row-normalised generalised contributions

$$q_{ij}=\frac{1}{S_{jj}}\sum_{h=0}^{H-1}[(A^hS)_{ij}]^2,\qquad w_{ij}=100q_{ij}/\sum_k q_{ik}.$$

Brent’s net score is $\sum_{i\ne B}w_{iB}-\sum_{j\ne B}w_{Bj}$. A positive value indicates a larger outward sum. At one week $A^0$ is the identity, leaving only contemporaneous covariance. The [network code](../research/09_transmission/src/network.py) implements the decomposition. The three milestone matrices in each of three horizons permit independent checks of row sums and direction.

Different clocks, overlapping windows and joint news events limit causal interpretation. The [paper](paper.pdf) reports sample limits, estimates and sources.

## How much does one Friday matter?

For each Friday I used 104 weekly observations, including the week ending on that date. The next window drops one week and adds one. To compare periods I averaged the Friday scores with equal weights, keeping the same six markets and four-week horizon. The overlapping windows rule out interpreting these as independent draws.

For the sensitivity check I used each series’ own sample quantile within the window. I replaced only observations above that cut-off with the cut-off itself, then standardised the capped data and refitted the VAR. I repeated this separately at 0.95 and 0.99. The [three dates](../data/caps.csv) are the dates with published matrices. A cap can increase the net score because it changes both directions and all the fitted coefficients. The separate sentiment split excludes gold and uses different groups of weeks.
