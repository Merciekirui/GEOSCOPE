-- Compare date availability under each screening rule.
SELECT month, six_present, old_alternative, any_screened, multiple_sources, strict FROM monthly_coverage ORDER BY month;

-- Compare sources without choosing a winner.
SELECT date, wanjawa, cbk, axys, kenyastocks, spread FROM nasi_checks WHERE hold ORDER BY date;

-- Examine the eight complete UTC collection days only.
SELECT date, records, keywords, screened, gkg_mean, finbert_mean FROM news_days WHERE all_files ORDER BY date;

-- Keep later editions out of a historical query. The day cut-off is exclusive.
WITH vintage AS (
 SELECT *, ROW_NUMBER() OVER (PARTITION BY series, date ORDER BY issue DESC) AS rn
 FROM fx_vintages WHERE issue < '2026-08-12'
)
SELECT series, date, issue, as_published FROM vintage WHERE rn=1 AND series='DTWEXBGS' ORDER BY date DESC LIMIT 5;

-- Candidate descriptive histories are separate from the strict forecasting view.
SELECT market, feed, phase, COUNT(*) AS rows FROM descriptive_features GROUP BY market, feed, phase;
SELECT COUNT(*) AS cleared_rows FROM strict_candidates;
