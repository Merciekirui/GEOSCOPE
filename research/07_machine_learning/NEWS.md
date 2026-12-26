# Development news archive

The price experiment never reads news features. This separate acquisition extends the 2015 to 2023 development coverage with five consecutive weekdays from 2 to 6 October 2023. All five had 96 quarter-hour files in the project’s GDELT inventory. The dates form a coverage sample and cannot represent the broader period.

| UTC day | Batch files | Records | Scored candidates |
|---|---:|---:|---:|
| 2 October | 96 | 155,932 | 164 |
| 3 October | 96 | 179,690 | 154 |
| 4 October | 96 | 183,506 | 220 |
| 5 October | 96 | 184,300 | 149 |
| 6 October | 96 | 172,795 | 81 |

## Screening and limitations

Of 876,223 records, 874,410 had readable titles. The screen uses an oil term, an additional supply or geopolitical term, exclusion patterns for unrelated oils, English language confidence at least 0.90 and within-day deduplication by normalised title or cleaned URL. The exact rules appear in acquire/sample.py and acquire/score.py. They can miss relevant material, include irrelevant matches and retain near-duplicates.

FinBERT class probabilities were calculated for 768 candidates. Negative was the largest probability for 158. The signed score is positive probability minus negative probability. Financial polarity is distinct from the direction of an oil supply shock. The original GDELT document tone remains the primary planned sentiment measure. Human annotations are still required.

Publication tags were missing or invalid for 512 records and later than the GDELT batch for eight. Another 248 tags appeared chronologically plausible but remain unverified. No record carries verified historical score availability. The batch identifies archive timing only.

The accumulated sample has 8,172 screened records across 36 dates carrying titles. This includes ten development dates, eight in validation and 18 in 2026. Four older sample dates have missing title fields. Never recode those as quiet days. The methodology requires 252 mature training pairs, including at least 100 covered news dates. All ten development dates would have to qualify before 90 additional dates could suffice. At present no window satisfies the strict timing checks.

## Next experiment

Prioritise consecutive pre-2024 coverage. Verify publication, first observation, ingestion and scoring completion in UTC. Reconstruct each rolling 24-hour information window before the local cut-off. Check feed continuity and re-deduplicate within windows. Independently annotate a stratified sample. Compare identical dates and volume features with and without document tone. International and Kenyan destination tests require separate local cut-offs.

## Reproduction

The private inputs contain the dated batch URLs and digests, the five selected dates, per-record probabilities and hashed identifiers, model file hashes and prior daily aggregates. The archive excludes the raw headline text, downloaded news files and FinBERT weights. Treat the research extracts as private pending redistribution review.

The default audit works offline from these tables. For an optional refresh, work in a disposable copy. From acquire, run python download.py with curl available. Rerun to retry failed batches. For scoring, obtain the three files listed in input/model_hashes.csv, use the recorded filenames under acquire/raw and verify hashes. Run python score.py on Linux with libseccomp, langid 1.1.6, tokenizers 0.21.4 and onnxruntime 1.32.0. Inference disables sockets and processes up to 16 titles per batch, grouped by date and sorted by record ID. Quantisation can make scores sensitive to batch membership. Return to the project root and run python src/news.py with an existing output folder.

[GDELT data](https://www.gdeltproject.org/data.html) · [GKG codebook](https://data.gdeltproject.org/documentation/GDELT-Global_Knowledge_Graph_Codebook-V2.1.pdf) · [Title availability](https://blog.gdeltproject.org/gkg-2-0-now-includes-page-titles/) · [FinBERT model](https://huggingface.co/Xenova/finbert)
