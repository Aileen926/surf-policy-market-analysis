# MySQL extension: raw data to independently verified event windows

This directory contains the complete original-data workflow plus two clearly
separated public demonstrations. All commands below assume the repository root.

## Fast demo — SQLite, no MySQL credentials

```bash
python sql_extension/demo.py
```

Creates 3 fictional Excel events and 20 weekday dates in a temporary directory,
loads clean inputs into SQLite and runs `sql/03a_event_windows.sql` with MySQL view
DDL adapted. A `DATEDIFF` compatibility function is supplied. It calls the same
independent Python reference/comparison functions as the original MySQL validator.
Expected: 45 rows match; deliberately changing one return produces one discrepancy.
This exercises window joins and validation, not MySQL-specific cleaning/permissions.

## Full synthetic MySQL demo

Requires MySQL 8.0.35+ (original run 8.0.46), a running server and an account with
permission to create a database and views. Passwords are entered in a terminal.

```bash
python sql_extension/scripts/05_demo.py --build-sql
```

Open `sql_extension/outputs/demo_setup.sql` in Workbench. Enable **Query > Stop Script
Execution On Errors**, then run once. It creates `surf_sql_demo`; if that database
already exists, stop rather than repeating inserts. It never deletes a database.
The script reuses `01_raw_tables.sql`, `02b_clean_views.sql`, and `03a_event_windows.sql`.
It loads 5 synthetic event records and 34 synthetic trading dates, yielding 75 rows.

Validate using an existing account that has SELECT on `surf_sql_demo.*`:

```bash
python sql_extension/scripts/05_demo.py --validate --user YOUR_MYSQL_USER
```

For the local `surf_user` created during the tutorial, an administrator can grant:

```sql
GRANT SELECT ON surf_sql_demo.* TO 'surf_user'@'localhost';
```

The saved November 16, 2026 synthetic MySQL report is included in
`docs/synthetic_mysql_validation.json`: 75 rows, all checks passed. This release
retains the same SQL matching logic; the live MySQL run is not repeated automatically
when preparing a public copy. The fast SQLite demo is rerun during release checks.

## Original research inputs (not included)

Place `会议总表.xlsx` and `98-24数据.xlsx` in a private folder outside the repository,
or under ignored `sql_extension/local_inputs/`. Use `--source-dir` for a custom path.
The importer verifies headers. It preserves raw fields, file/sheet/row provenance,
SHA-256 and Excel cell/formula metadata; cached formula values are imported.

| Order | Run | Meaning |
|---|---|---|
| 1 | Workbench: `sql/00_setup.sql`, `sql/01_raw_tables.sql` | Database and raw schema |
| 2 | `python sql_extension/scripts/01_import_raw.py --user YOUR_USER --source-dir /path/to/private/files` | Import raw Excel |
| 3 | Workbench: `sql/01_check_import.sql`, `sql/02a_quality_checks.sql` | Inspect missing values, formats and duplicates |
| 4 | Workbench: `sql/02b_clean_views.sql`, `sql/02c_check_clean.sql` | Parse dates, normalize units, flag candidate duplicates |
| 5 | Workbench: `sql/03a_event_windows.sql`, `sql/03b_check_windows.sql` | Sequence sessions, anchor T0, join offsets and returns |
| 6 | `python sql_extension/scripts/04_validate_windows.py --user YOUR_USER --source-dir /path/to/private/files` | Independent validation and export |

SQL paths in this table are relative to this directory. Use an administrator for
schema setup; the importer/validator needs SELECT and INSERT on `surf_sql_extension.*`.
Use `--host` and `--port` when needed. Do not save credentials in source files.
Importing into nonempty raw tables stops safely instead of appending duplicates.
The SQL audit scripts contain original-file expected counts, not demo counts.
Investigate errors or unexpected counts before continuing.

## Outputs and interpretation

Validation writes a timestamped JSON report, mismatch CSV and, only after PASS, the
MySQL output CSV to ignored `outputs/`. `--reference-only` and `--dry-run` are not
live-database verification. The output key is `(event_id, relative_day)`; validation
pairs rows using source file/sheet/row and offset, not assumed database ID values.

See `docs/data_dictionary.md`, `docs/validation_summary.json`, and
`sample_data/README.md`. The public expected sample CSV is a Python reference,
not an original-data or MySQL export. Original row-level observations are excluded.
