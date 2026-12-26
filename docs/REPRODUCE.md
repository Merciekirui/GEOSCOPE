# Reproduction guide

## Public checks

Run from the extracted repository root using Python 3.12. The public command, test suite and dashboard builder need no network or third-party packages.

```bash
python review.py --year 2026 --metric MAE
python -m unittest discover -s tests -v
python tools/build_dashboard.py --check
```

Expect a pre-March mean of 1.73361%, a March mean of 5.43017% and a four-week March net score of 17.86155. The tests verify input digests, equal model counts, row-normalised shares, sign conventions, family adjustment and quarterly weighting. Use python tools/build_dashboard.py to regenerate the offline HTML from the template and local tables.

For the three notebooks, create a separate environment, install the optional requirements below and open the notebooks from the root. Run all cells in order. The stored outputs include plots. No working-directory changes are required when launched from the repository or notebooks folder.

```bash
python -m venv .venv
python -m pip install -r requirements-notebooks.txt
python -m jupyter lab
```

Activate the environment after creating it, before running pip. On Windows PowerShell use `.venv\Scripts\Activate.ps1`. On macOS or Linux use `source .venv/bin/activate`.

Editable paper and brief sources live in docs. Render with Playwright and a local Chromium installation, with Lato and Lora available. Use the CHROME environment variable to specify the executable if needed. The printed files were checked with these fonts. Other fonts can change pagination. Positive values printed by the renderer indicate space above each footer.

```bash
python -m pip install playwright
python -m playwright install chromium
python tools/render.py docs/paper.html docs/brief.html
```

## Private replay

Keep all private material outside this repository. The GEOSCOPE Phase 11 private archive supplies frozen intermediate inputs, results and its own code. From the extracted private root, install its requirements in a separate environment. Its replay writes to a new directory.

```bash
python -m pip install -r requirements.txt
python run.py --out replay
```

Without a separately authorised matching S&P 500 file the replay uses saved aggregate probabilities for that market and omits its extra-delay refits. The full command is `python run.py --out replay_full --sp /path/to/SP500.csv`. The required digest is recorded in [the audit guide](../research/11_audit/README.md). Strict assertions stop a mismatched version. A changed provider download is a new experiment.

To recreate the Phase 11 public summaries, return to this repository root with pandas 2.2.3 and numpy 2.3.5 installed. The exporter reads the original private input and results folders. Use a fresh output directory outside Git.

```bash
python tools/export.py /path/to/GEOSCOPE_Phase11 ../new_summaries
```

The exporter rebuilds 17 tables. Two additional tables come from Phase 8. Use the ridge rows with no extra delay, period 2026, from its bootstrap results for news_intervals. For geopolitical use the geopolitical rows in subsets, rename positive to covered and omit subset and train_news_min. The source registers come from the audited catalogue. All final data tables have recorded SHA-256 digests. Small floating point differences are possible across platforms.

## Verification boundaries

The audit reconciled 362 model score rows and 2,700 related forecast comparisons. It refitted monthly XGBoost and the primary ridge forecasts. Many other models were checked by rescoring frozen predictions. Network verification checks normalisation and the accounting direction. This public distribution does not reconstruct restricted daily histories, authenticate historical availability or reproduce human labels. The GitHub Actions workflow runs the public commands on a future push. No remote run is claimed.
