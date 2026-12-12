# Release audit — December 12, 2026

## Completed in this release

- Inspected the original SURF Python scripts, full SQL extension and the separate
  compact `policy-event-data-validation` demo.
- Restored the complete MySQL sequence: raw schema/import, quality checks, clean
  views, trading-day matching and independent validation.
- Combined the compact SQLite demo with the full validator and SQL files. There is
  one validator implementation rather than divergent compact/full copies.
- Refactored Python matching/statistics/plotting with documented CSV inputs,
  explicit coverage checks and CLI paths. Legacy sources are listed by hash.
- Generated and visually inspected a labelled synthetic chart. No original empirical
  chart is represented as independently reproduced.
- Added project and component READMEs, data dictionary, contribution/scope notes,
  dependency files and a Chinese upload guide.
- Examined the saved real-data report (2355 rows, PASS) and saved synthetic MySQL
  report (75 rows, PASS). Included only aggregate validation evidence.

## Checks performed

| Check | Result |
|---|---|
| Fast SQL/SQLite demo | 45 rows, no discrepancies; one intentional return error caught |
| Python research demo | 75 rows; CSV, analysis notes and chart generated |
| Research tests | 5 passed: reference consistency, duplicate market date, coverage, missing/duplicate offsets, compounding order |
| Validator tests | 6 passed: reference/boundaries, missing/duplicate rows, date, return units, lineage and IDs |
| MySQL sample setup builder | Generated successfully from the complete SQL files |
| Syntax and relative local links | Checked during packaging |
| Public-file scan | No hard-coded credentials, original Excel data or user-specific absolute paths found in selected files |

Tested in an isolated Python 3.13 environment. `requirements-tested-py313.txt`
records the resolved packages. Existing original project environments were not
modified. The live authenticated MySQL server was not rerun for this release;
previous reports are historical evidence, and SQLite is not a substitute for
checking MySQL-specific syntax or permissions after future changes.

## Deliberate exclusions and unresolved work

- No raw market workbooks, original output CSVs, database dumps or secrets.
- No claim that 157 records represent verified independent events.
- No original poster, industry/Stock Connect outputs or unverified hard-coded chart.
- No new FOMC reconciliation or causal/abnormal-return model.
- No independently verified exchange calendar or announcement-time correction.
- No blanket authorship claim over all team research or an automatically assigned
  open-source license. Team contributions and intended redistribution should be
  reviewed before choosing a license.

## Upload status

Local publishable folder and filtered ZIP prepared. No Git repository was created,
no commit was made, and no files were uploaded to GitHub.
