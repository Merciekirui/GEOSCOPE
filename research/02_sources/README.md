# GEOSCOPE | Acquisition and audit

Mercy Chepkorir · 24 December 2026 · Independent computational finance research

The private archive freezes research extracts and their checks. The public code archive contains the audit scripts and catalogue schema with source links. It leaves out observations, checksums, source URLs for individual articles and computed outputs. No public upload has been made.

## Reproduce the private audit

Unzip and open the GEOSCOPE_Audit folder. Use Python 3.12 with the pinned packages. Run without the Python optimisation flag because checks use assertions.

```bash
python -m pip install -r requirements.txt
python src/verify.py
```

This verifies SHA-256 fingerprints, rebuilds the audit folder from the dated data folder and checks results. No network is needed after installing the dependencies. Existing audit tables of the same names are overwritten. The snapshot contains normalised extracts, not all original downloads. It cannot reconstruct the complete historical release record.

For a fresh pull of selected provider files, list sources first. The optional command downloads to a new folder. It does not turn new files into verified inputs.

```bash
python src/fetch.py fresh --list
python src/fetch.py fresh --only DCOILBRENTEU.csv
```

Use these steps for the public version too. For full reproduction supply the private data folder or independently assemble the documented inputs. The frozen verify.py assertions apply to this snapshot alone. The API endpoints can change, FRED coverage rolls forward and providers revise histories. Record a new retrieval date and reconcile differences on any refresh.

## Reading the evidence

Start with audit/register.csv for the 22 series and evidence collections, counts, sample endpoints, terms, frequency, sources and use in the project. Several collections derive from the same underlying source. Catalogue entries point to the physical file containing each series. Monthly and daily coverage matrices contain counts and presence flags, never returns. six_present uses the bulletin USD/KES series, NASI, the Forexite candidate, Brent, DGS10 and the S&P date mask. strict_ready is deliberately held at zero pending historical availability evidence. It is a research hold, not a market observation. Neither the FX cross-check nor the alternative gold measure fills a gap. All period ends are inclusive.

### Markets and controls

FRED exports were filtered to nonblank values dated from 1 January 2015 to 23 December 2026. Series start and release lags differ. SP500_dates records only the dates with non-missing index levels. Reacquire permitted levels from FRED separately. Never fill a missing market date with a prior quote. The NYSE calendar was generated using exchange_calendars 4.13.4, XNYS, with UTC session open and close. It supplies a secondary schedule, not the timestamp at which FRED published data. Other venues require independent calendars.

The Fed H.10 dates come from releaseDates.json. For each 2026 release the dated HTML table supplied five calendar columns and the row headed “1) BROAD”. The parser checked dates against headings and excluded ND. The 250 release observations include five dates repeated in a later issue and three December 2025 observation dates. Use issue dates, retain original versions, and obtain exact times before intraday use. Other macro vintages remain unverified.

CBK_evidence contains dated rows from Tables 1 and 6 in 34 Central Bank of Kenya bulletins. Source links and issue dates are included. Repeated values preserve provenance. Parsing excluded weekly total rows. The screen rejects weekends and dates more than 18 days before an issue, then holds out all remaining conflicting values for the same instrument and date. The 14 August NASI point of 213.13 is also held out because of its isolated jump and reversal. These screening choices require review. The two Kenyan columns are not a complete exchange calendar. Check May and July first. The CBK-filtered Frankfurter indicative rate is a separate history. The FX comparison uses a tolerance of half a cent plus numerical rounding. The long series has one Sunday and one mismatch. FX_screened excludes both. The two providers are not averaged.

For gold, a single weekday XAUUSD minute bar close at 17:00 archive time was selected in Forexite files, under the provider’s GMT+1 label. The selection is exploratory. The 1 January and 3 April files were flat and the 13 November file could not be retrieved. The archive time, quote side and actual first availability need confirmation. A separate Frankfurter blended reference includes weekends and differs in timing. Do not combine the series.

### News

The GDELT master list was grouped by UTC filename date through 23 December. A listed file only indicates an archive entry. For 2 March all 96 standard GKG files were checked against listed byte counts and decompressed. Twelve additional 09:00 UTC files sampled dates around and after the disruption. Batch records contain their source URLs. The GKG codebook describes document tone. GKG_candidates contains metadata only. Treat URLs as untrusted strings and inspect fields as text. No linked article was required to run the audit.

Candidate selection uses lower-case decoded URL paths. Require oil, brent, crude or petroleum plus one of iran, strait, hormuz, tanker, tankers, pipeline, sanctions, sanction, war, gulf, exports, supply, shipping, blockade or disruption as separate words. Remove fragments. This screen can miss relevant reports and retain irrelevant ones. URL uniqueness does not resolve syndication. A 14-digit PAGE_PRECISEPUBTIMESTAMP is an unverified publisher tag. The batch time is not proof of first usability. Label relevance, near-duplicates and news direction before training. A complete batch day still cannot establish the history required by H1.

Daily GPR, acts, threats and newspaper volume are from Caldara and Iacoviello, Measuring Geopolitical Risk (2022), downloaded 24 December 2026. The San Francisco Fed measure uses the Data sheet of its daily news sentiment workbook. Neither series is a direct oil-specific sentiment measure. Topic extracts are daily subsets from [Geotone / GDELT](https://geotone.news), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with date, matched count, tone and coverage share retained. Missing tone stays blank.

### Rights and use

Keep private extracts and outputs outside public Git repositories until each licence is verified. See register.csv for the source-specific assessment. A website or API being accessible does not establish permission to redistribute. The oil chronology records dated summaries and sources, not a measure of causal effects. For the February event the April account is retrospective. Do not feed later publications into earlier forecasts.
