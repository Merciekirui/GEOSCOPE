# Reproduction guide

## Public checks

Clone or download the project. Run these commands from its root using Python 3.12. The public command, test suite and dashboard builder need no network or third-party packages.

```bash
python review.py --year 2026 --metric MAE
python -m unittest discover -s tests -v
python tools/build_dashboard.py --check
```

Expect a pre-March mean of 1.73361%, a March mean of 5.43017% and a four-week net score of 17.86155 on 27 March (the peak, not the monthly mean). The tests verify input digests, equal model counts, row-normalised shares, sign conventions, family adjustment and quarterly weighting. Use python tools/build_dashboard.py to regenerate the offline HTML from the template and local tables.

For the three notebooks, create a separate environment, install the optional requirements below and open the notebooks from the root. Run all cells in order. The stored outputs include plots. No working-directory changes are required when launched from the repository or notebooks folder.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-notebooks.txt
python -m jupyter lab
```

### macOS and Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-notebooks.txt
python -m jupyter lab
```

### PDF and browser checks

Run these commands with the environment active. Installing dependencies requires network access. The browser checks exercise all nine Kenyan comparisons and three publication delays at desktop and mobile widths.

Editable paper and brief sources live in docs. Render with Playwright and a local Chromium installation, with Lato and Lora available. Use the CHROME environment variable to specify the executable if needed. The printed files were checked with these fonts. Other fonts can change pagination. Positive values printed by the renderer indicate space above each footer.

```bash
python -m pip install playwright
python -m playwright install chromium
python tests/browser_dashboard.py
python tools/render.py docs/paper.html docs/brief.html
```

## Refitting with the original inputs

Keep all private material outside this repository. To refit the models you need the original frozen observations and a matching input manifest. These are excluded from the public download. With authorised copies in a separate working copy of research/11_audit, install its requirements in a separate environment. Its replay writes to a new directory.

```bash
python -m pip install -r requirements.txt
python run.py --out replay
```

Without a separately authorised matching S&P 500 file the replay uses saved aggregate probabilities for that market and omits its extra-delay refits. The full command is `python run.py --out replay_full --sp /path/to/SP500.csv`. The required digest is recorded in [the audit guide](../research/11_audit/README.md). Strict assertions stop a mismatched version. A changed provider download is a new experiment.

To recreate the audit summaries, return to this repository root with pandas 2.2.3 and numpy 2.3.5 installed. The exporter reads the original authorised input and results folders. Use a fresh output directory outside Git.

```bash
python tools/export.py /path/to/audit ../new_summaries
```

The exporter rebuilds 17 tables. Two additional tables come from the language experiment. Use the ridge rows with no extra delay, period 2026, from its bootstrap results for news_intervals. For geopolitical use the geopolitical rows in subsets, rename positive to covered and omit subset and train_news_min. The source registers come from the audited catalogue. All final data tables have recorded SHA-256 digests. Small floating point differences are possible across platforms.

## Verification boundaries

The audit reconciled 362 model score rows and 2,700 related forecast comparisons. It refitted monthly XGBoost and the primary ridge forecasts. Many other models were checked by rescoring frozen predictions. Network verification checks normalisation and the accounting direction. This public distribution does not reconstruct restricted daily histories, authenticate historical availability or reproduce human labels. The [Public replication workflow](https://github.com/Merciekirui/GEOSCOPE/actions/workflows/checks.yml) runs the standard-library tests, dashboard consistency check and MAE review on pushes and pull requests. The [v1.0.0 run](https://github.com/Merciekirui/GEOSCOPE/actions/runs/51978365764) passed. Browser checks and model refits are separate.

## Check the Friday chart

From the repository root, run `python tools/plot_weekly.py` with Matplotlib installed. This redraws the figure from the 26 Friday rows with panel Six and horizon 4. The first nine and next four rows give the pre-March and March averages respectively. The standard tests also check the observations against the published text.

The extra table, `caps.csv`, comes from the [transmission calculation](../research/09_transmission/), separately from the audit export. For a full refit, use the authorised six-market inputs, including the matching index file. In the resulting caps table keep panel Six and write the existing columns in order with 11 significant digits. The results cover three dates and two caps. The public tables let you check the subtraction and compare caps without the underlying prices.
