# Historical news and provenance

Use this as a coverage audit. The price code never joins news records. The sample adds one Wednesday per November in 2015–2025, choosing the earliest with all 96 quarter-hour files listed in the prior project inventory. This stratified check cannot estimate the frequency of geopolitical events. The private days.csv records choices and selected dates. Files were retrieved and their compressed byte hashes retained. One timeout succeeded on retry.

## New samples

- GDELT supplied 1,056 files, 2,444,658 records and 1,180,748 readable page titles. All files were parsed. [Page titles began in September 2019](https://blog.gdeltproject.org/gkg-2-0-now-includes-page-titles/). The four earlier sample days have missing news measures, even though the files contained records.
- Title candidates contain oil, Brent, crude, petroleum, OPEC or WTI. A second screen matches a supply or geopolitical term, excludes several unrelated oils and requires English language confidence of at least 0.90 from langid. The first occurrence per UTC date is used, removing repeats of the normalised title or tracked-parameter-cleaned URL. This does not resolve near-duplicates or syndicated versions across days.
- The 989 screened titles include 784 from 2019–2023 and 205 from 2024–2025. The screen can miss genuine events or keep false matches. Independent relevance labels are still required. news_days.csv combines seven new title-bearing dates with 24 previously sampled dates and leaves four early dates unscored. The 31 dates with titles include 13 before 2026 and five before 2024. In total they contain 7,404 screened title records. The private package carries the old daily aggregates and the new per-record scores without the publisher headlines.
- Document tone is the first GDELT tone field. FinBERT signed tone is positive probability less negative probability. A negative classification is the largest probability being negative. The 989 new records include 201 such classifications. Missing or invalid publisher tags affect 617 records. Another 21 tags postdate their batches. The other 351 have ordered tags without verified publication and readiness. All new historical availability fields remain empty. Archive timestamps describe batches and cannot validate real-time delivery.
- [EIA Today in Energy](https://www.eia.gov/todayinenergy/archive.php?my=2015) contributed 2,523 distinct agency entries from 11 annual archive pages. Keyword flags identified 581 oil candidates, including 114 with a narrower context match. The private index preserves date, ID, title and link. This source helps check event narratives and remains a separate population.

## Requirements before testing sentiment

Reconstruct each rolling 24-hour window ending before the local cut-off. Record publication, first observation, ingestion and scoring completion separately. Require continuous coverage, re-deduplicate within each window and review independent annotations. A complete UTC day is not necessarily a valid input window. Require 252 mature training pairs, including 100 covered news dates. The five initial sampled dates leave a gap of at least 95 additional dates even if all five later qualify. None currently meets the strict timing rule.

## Optional source refresh in a disposable private copy

Use the frozen inputs for normal replication. Refresh scripts write to the input directory. Preserve the original private files and checksums and review any differences from a new collection. Keep raw files and news metadata private until redistribution terms have been checked.

- Run python acquire/eia.py and python acquire/articles.py from the project root with Beautiful Soup 4.15.0 and curl.
- From acquire, run python download.py. Re-running retries failed batches. Check all file statuses. The collection uses the [GDELT GKG 2.1 format](https://data.gdeltproject.org/documentation/GDELT-Global_Knowledge_Graph_Codebook-V2.1.pdf).
- For optional title rescoring, obtain the [quantised FinBERT files](https://huggingface.co/Xenova/finbert) from input/model_hashes.csv and place them under acquire/raw using the recorded local names. Verify every digest. From acquire run python score.py with Linux libseccomp, langid 1.1.6, tokenizers 0.21.4 and onnxruntime 1.32.0. Inference blocks socket creation and works in batches of 16 by date and record ID. Quantised predictions can vary by batch composition. No model weights are bundled.
- Return to the root and run python src/news.py with an existing output directory. The two output tables are agency.csv and news_days.csv. The earlier daily aggregates come from Phase 5 and remain fixed.
