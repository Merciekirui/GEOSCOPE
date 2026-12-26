# Research code map

These folders retain the stages’ own file layouts to preserve local imports. Run stage-specific commands inside that folder, with its own dependencies and authorised source inputs. Original readmes describe the evidence and file structure at that point in the research. They can name private exports, diagnostic dashboards or earlier coverage counts. Use the root working paper and data dictionary for the consolidated interpretation.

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

The early stages include source scripts selected from working folders. Later stages use the code releases with private inputs and original execution outputs omitted. To review without private inputs, use the [public guide](../docs/REPRODUCE.md). Download scripts access third parties. Check licences and save new editions separately. The old exploratory dashboard templates require private build inputs. The consolidated dashboard runs offline.
