# Research code map

For the numbers in the paper, start with the [public checks](../docs/REPRODUCE.md). The folders below explain how I got from source files to those tables. Each README gives a starting command and identifies the parts that need original observations.

Keep the folders together. The scripts resolve shared imports from their own paths, but read and write the experiment’s data relative to the working directory. Run each command from its stated folder and use separate environments when package versions differ.

| Folder | Function |
| --- | --- |
| [01_protocol](01_protocol/) | Proposed comparisons, simulation fixture and test design |
| [02_sources](02_sources/) | Initial source checks, fetch and audit routines |
| [03_cleaning](03_cleaning/) | Private database construction, SQL and verification |
| [04_exploration](04_exploration/) | Event descriptions, market diagnostics and text exploration |
| [05_features](05_features/) | Feature preparation, dates, missingness and agreement rules |
| [06_econometrics](06_econometrics/) | Rolling references, conditional variance filters and loss calculations |
| [07_machine_learning](07_machine_learning/) | Training, selection, forecasts and model explanations |
| [08_language](08_language/) | News filtering, language scores, alternative subsets and human review |
| [09_transmission](09_transmission/) | Cross-market forecasts and rolling networks |
| [10_regimes](10_regimes/) | Sentiment groups, filters and asymmetric effects |
| [11_audit](11_audit/) | Independent calculations and stability tests |

## Where to change shared code

- [shared/sample.py](shared/sample.py) retrieves one GDELT batch. [shared/offline.py](shared/offline.py) blocks network connections before local inference on Linux. Run them in separate processes.
- [shared/cues.py](shared/cues.py) contains the language filters used across the later experiments.
- [model.py](06_econometrics/src/model.py) supplies the econometric forecasts. The [price panel](07_machine_learning/src/panel.py) also supplies the language experiment.
- [Transmission](09_transmission/src/) holds the market, release and network routines used by the regime analysis. The audit has a separate implementation for its independent checks.
- Where two experiments have the same command, the shorter entry point runs the original script with the current experiment’s inputs. Keep the current working directory when following these calls.

The early news samples cover fewer dates than the final [archive register](../data/coverage.csv). I kept these experiments separate so the added dates and changing eligibility rules remain visible. Treat a fresh provider download as a new input until its fingerprint matches.
