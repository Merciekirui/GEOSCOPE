# Data provenance and reuse

The code package is intended for a GitHub review. Keep the private package, local archives, dashboard and copies of third-party data out of the repository. Source terms vary and the dashboard presents research estimates. No third-party rights are transferred. The input hashes identify the exact private snapshot. Refreshing data creates a different experiment.

## Carried forward

- The Phase 5 feature snapshot supplies markets.csv, catalogue.csv and kenya_sources.csv. The cleaned grid retains earlier quality exclusions. The Nairobi history uses Barack Wanjawa’s Mendeley Data editions under CC BY 4.0. See [all six citations](kenya_sources.csv) for dates, DOIs and licences. We selected the NASI column, preserved flagged gaps, transformed it into absolute returns and aggregated by week. KenyaStocks is a separate short descriptive series. USD/KES uses the CBK feed via Frankfurter.
- Oil comes from EIA via FRED. Currency comparisons use H.10, with the euro inverted to currency units per US dollar. US10Y uses Treasury yield data. [Source links](sources.csv) include the specific foreign exchange series.
- The Phase 8 private snapshot supplies brent.csv, editions.csv and changes.csv for Brent vintage reconstruction, issues.csv for the scheduled news comparison, complete_days.csv for the full-day archive, and model_hashes.csv. The new work preserves these files. Each Brent edition is reconstructed using its last observation and replacement records.
- S&P Dow Jones Indices owns the [S&P 500 series](https://fred.stlouisfed.org/series/SP500). The study used a local copy of the [FRED CSV](https://fred.stlouisfed.org/graph/fredgraph.csv?id=SP500), dated 27 December 2016 to 23 December 2026. The SHA-256 digest is bf73913b5dd34f084b86c4430410dca0f066621c5d7ac3f2ddbd3d309bb9f16c. Check permission before use. Neither package contains the index file, its daily returns or row-level forecasts involving that index. The date-only timing ledger retains index coverage. The changing FRED download may not reproduce that snapshot. The programme deliberately rejects a different digest.

## Additions

- gold.csv covers 533 weekday files between 18 December 2023 and 31 December 2025. The Forexite rule uses one XAU/USD close stamped 17:00 on the archive clock, requiring multiple distinct closes in that day’s data. Six flat days and one missing reference were excluded. The extension precedes the 2026 data from the same provider. This is a quote proxy, not an official fixing.
- dollar.csv condenses 269 archived DTWEXBGS editions dated 1 November 2021 to 21 December 2026. The ledger includes each file digest and the selected date pair. The URL pattern is in acquire/dollar.py.
- full_batches.csv contains two sets of 96 GDELT GKG files for 21 and 25 February 2022. These surround the 22 to 24 February dates collected in Phase 8. The two new dates contain 239,788 records. full_titles.csv retains derived features and hashes for 404 screened English-language records, without titles, article text or URLs. The 41 readable full days contain 9,446 retained records in total. Four other complete sets have no readable titles. Same-day duplicate checks cannot remove all syndication. [GDELT documentation](https://www.gdeltproject.org/data.html) and the [quantised FinBERT model](https://huggingface.co/Xenova/finbert) describe the sources. Tone in the daily forecasts is GKG document tone. The new headline scores are descriptive only.
- results/eligibility.csv records anchor filtering. Eligible rows still require an accepted monthly fit. results/paired.csv contains only non-index rows. An empty p-value denotes insufficient support. market denotes the other market in both directions. The units in reverse tests are always Brent percentage points.

## Optional acquisition in a fresh working copy

The supplied private snapshot runs offline. To audit acquisition separately, use a fresh working directory with the project code and a copy of input. Retain the original ledger for comparison. The scripts request external files and write caches under tmp or acquire. Use Linux with curl and libseccomp.so.2 for the optional scoring step.

1. Install acquisition.txt with pip. Run python acquire/gold.py, python acquire/dollar.py and python acquire/condense.py from the project root. Check all requested dates before condensation. The latter two scripts use the existing vintage catalogue.
2. For the two extra news dates, run python full.py from acquire. Rerun to retry failed files. For inference, supply the three model files named in input/model_hashes.csv under acquire/raw after reviewing their terms. Verify hashes. From acquire run python score.py full. The inference process blocks new sockets and fails if the restriction cannot be enforced. Local intermediate title caches are private.
3. Compare all digests and counts with the supplied input manifest before any analysis. Do not replace the frozen research inputs.

Earlier data preparation is a dependency. Acquisition scripts only cover the additions described here. A public checkout can run the mathematical unit tests. A private checkout can recreate all non-index panels from the supplied data.
