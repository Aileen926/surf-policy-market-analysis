# Historical Chinese-policy return reproduction

MySQL 8.0.46 reproduced the original SURF Chinese-policy mean-return and cumulative-wealth figures. Python independently checked trading dates, record IDs and all three return types against source data and the old Excel outputs. This module is separate from the repository's synthetic demos.

## Saved results

- 157 source-event records; 6543 daily index observations.
- 2355 event-window rows per date version.
- 7065 legacy return values compared, zero mismatches at absolute tolerance `1e-10`.
- Maximum return difference: approximately `5.01e-19`; maximum cumulative-wealth difference: `2.22e-16`.

![Mean returns](figures/01_return_trends.png)

![Cumulative wealth](figures/02_cumulative_wealth.png)

[Original-versus-SQL comparison](figures/03_original_vs_sql.png) and [validation evidence](reports/validation_report.json).

## Method

SQL normalizes dates and return units, assigns trading-day numbers, selects T0 as the first available index date on or after each event date, and joins offsets -7 through +7. Total returns are divided by 100; overnight/intraday inputs are already decimal returns. SQL also calculates daily cross-record means and the legacy cumulative wealth: product of (1 + daily mean), beginning before day -7 with wealth 1.

`legacy` uses event dates from the original matched-return workbooks. `source` uses dates in the event input workbook. One record differs: 2012-11-08 versus 2012-11-15. The date mapping is explicit, preserving both versions; it is not a historical-date correction. Duplicate candidates remain. Identity matching uses type/name/date rather than row position, because old tables have different ordering. The old total-return workbook's summary row is excluded from the event sample.

## Public files and local inputs

`scripts/` and `sql/` contain the implementation. `figures/` and `reports/` are saved historical aggregate outputs. `docs/source_manifest.json` records required filenames and SHA-256 hashes, without local absolute paths. The public validation JSON omits the report title; numeric checks are unchanged.

**The historical run cannot be reproduced from this public repository alone.** Source redistribution rights have not been established. Authorized users must supply the six original workbooks listed in the manifest inside `historical_reproduction/data/source/`. Readers without these workbooks can use the repository's existing synthetic demos.

From the repository root, after installing Python 3.13 and starting MySQL 8.0+:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r historical_reproduction/requirements.txt
python historical_reproduction/scripts/reproduce.py --user root
```

Enter the MySQL password when prompted; it is not stored. The account needs permission to create the dedicated `surf_original_reproduction` database, tables and views. The existing `surf_sql_extension` database is not modified. Identical existing raw tables are reused; differing contents are rejected. The script checks source hashes before execution.

New runs write local files to `historical_reproduction/outputs/`, ignored by the repository's existing ignore rules. They do not overwrite the published `reports/` and `figures/` snapshots. View SQL checks in Workbench by opening `sql/03_checks.sql` after the script has populated your database.

## Saved report guide

- `daily_summary.csv`: 30 daily summaries across the two date versions. Filter `date_mode=legacy` for the reproduced figures.
- `mean_comparison.csv`: 45 old-versus-SQL mean comparisons.
- `cumulative_comparison.csv`: 45 old-versus-SQL cumulative-wealth comparisons.
- `date_sensitivity.csv`: changes associated with the single date difference.
- `sql_checks.json`: duplicate-key and completeness checks.
- `validation_report.json`: actual engine version, time, counts, errors and validation status.

## Scope and limits

Historical-data consistency is not evidence of causality or correctness of every input event date. These are observed index returns, not AAR/CAR. Overlapping windows, unresolved duplicate records and publication-time uncertainty remain. The script computes exploratory unadjusted t-tests locally; no claim is made that every old significance table was reproduced. FOMC, industry heterogeneity and the full poster are outside this reproduction.

The original team-study attribution in the root README continues to apply.
