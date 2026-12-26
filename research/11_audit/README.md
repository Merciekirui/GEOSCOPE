# GEOSCOPE | Phase 11 research audit

Mercy Chepkorir • Computational finance • 26 December 2026

Can geopolitical news sentiment improve forecasts of crude oil volatility, and how did oil volatility move through other markets in 2026?

**Finding.** On 243 matched Brent forecasts, document tone raised mean absolute error by 0.258% relative to a model with the same price, news-count and quiet-issue features. USD/KES showed a small, uncertain gain from adding oil. Estimated cross-market links changed with the horizon and the sentiment measure. These are retrospective tests. The real-time and human validation questions remain open.

## Start with the code

Tested with Python 3.12 on Linux. From the extracted project root, use an isolated Python environment. Keep assertions enabled.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v test_audit
```

The code package contains four checks on synthetic examples, source catalogues, scripts and input fingerprints. Only this package is intended for GitHub. It excludes results tables, raw observations, reader data and weights. The separate review notebook uses small embedded summaries and needs pandas, numpy, matplotlib and IPython.

## Reproduce the private analysis

Use the separate private archive locally. It already contains the code. Each output directory must be new. The main run never downloads data.

```bash
python run.py --out replay
```

The script verifies inputs and regenerates tables from frozen intermediate files. Without the restricted index, it reuses S&P 500 aggregate tests for the family correction and omits index delay rows. The saved results directory contains the full run. For a fresh full run on an authorised local copy of the exact Phase 9 series, use

```bash
python run.py --out replay_full --sp /path/to/SP500.csv
```

The expected SHA-256 is bf73913b5dd34f084b86c4430410dca0f066621c5d7ac3f2ddbd3d309bb9f16c. A later edition of the series can differ. The price file is excluded from both packages. The private snapshot should stay off public repositories. The source catalogue is broader than the tested panel. See METHODS.md for scope and limitations.

## Independent reading

Give each reader a separate copy of the Phase 8 reader archive only. Have them export the 40 pilot items separately, settle definitions, then freeze the guide. Readers label 60 blind items independently without scores. Keep A_Blind.csv and B_Blind.csv in a private returns folder. Preserve the original files, then run

```bash
python src/agreement.py returns input/review_key.csv adjudication
```

Review agreement and Cohen’s kappa before resolving disagreements. Direction uses only items both readers find relevant. Report the denominator. Constant labels can make kappa undefined. The sample deliberately includes borderline examples and cannot estimate market-wide prevalence.

## Optional acquisition

For research provenance only, the acquire directory contains the six-day extension and oil-label control. Run only in a disposable **private copy**, as they write inputs and produce local text caches. They require Linux, curl, libseccomp, acquisition.txt, and the three model assets named in input/model_hashes.csv under acquire/raw. Verify hashes before inference. From acquire, run python full.py and then python score.py full. To reproduce the oil control use python oil_labels.py /path/to/corpus.zip with the pinned GitHub archive in METHODS.md. These steps do not rebuild upstream phases, and newly obtained inputs can invalidate the manifest. Preserve the original snapshot.
