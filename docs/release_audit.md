# Release audit — December 2026

This document distinguishes initial demo packaging from the later historical-data
reproduction. Test outcomes below are recorded execution evidence, not a claim
that every test was rerun during this documentation update.

## Historical reproduction update

The December historical reproduction was executed against a separate local
**MySQL 8.0.46** instance, followed by independent Python verification. It did not
modify the original SURF database or original Excel workbooks. The temporary
instance was shut down after verification.

| Check | Recorded result |
|---|---|
| Source events / market observations | 157 / 6,543 |
| Window rows | 2,355 per date version; 4,710 across both versions |
| Legacy return values compared | 7,065 across total, overnight and intraday returns |
| Legacy return mismatches | 0 at absolute return tolerance 1e-10 |
| Independent Python dates, record IDs and return checks | PASS |
| Legacy daily means | PASS |
| Legacy cumulative wealth | PASS |
| Duplicate index/date keys and event/offset keys | None found |
| Incomplete matched windows | 0 in each date version |
| Repeat execution | Succeeded without appending duplicate source rows |
| Figure review | Two historical figures and one comparison figure visually checked |

Saved [validation evidence](../historical_reproduction/reports/validation_report.json)
records a maximum return difference of approximately 5.01e-19 and maximum
cumulative-wealth difference of 2.22e-16. The timestamp uses UTC; the run took place
on December 12 locally and is recorded as December 13 in UTC.

### Reproduction conventions

- The `legacy` date version uses the original matched-return workbook dates.
  The `source` version preserves the event-input dates.
- A single event-date difference, 2012-11-08 versus 2012-11-15, is explicit.
  No historical publication-date determination is claimed.
- Source-event identities are matched by type/name/date, accounting for reordered
  legacy rows. Ambiguous matches are rejected.
- The old total-return workbook's final mean row is excluded from the event sample.
- Duplicate candidate source records remain.
- Cumulative wealth follows the legacy convention: compound daily cross-event
  means from day -7, with initial wealth 1 before that day.

See the [method and run instructions](../historical_reproduction/README.md),
[SQL checks](../historical_reproduction/reports/sql_checks.json) and
[date sensitivity](../historical_reproduction/reports/date_sensitivity.csv).

## Initial release record — demo packaging

The initial release inspected the original SURF scripts and SQL extension,
restored the complete MySQL preparation sequence, integrated the compact SQLite
demo with the validator, and refactored the Python workflow around CSV interfaces.
It generated a clearly labelled synthetic chart. At that stage, historical
figures had not yet been independently reproduced; the later update above adds
that evidence for the two Chinese-policy figures only.

| Initial-release check | Recorded result |
|---|---|
| Fast SQL/SQLite demo | 45 rows, no discrepancies; one intentional return error caught |
| Python research demo | 75 rows; CSV, notes and synthetic chart generated |
| Research tests | 5 passed |
| Validator tests | 6 passed |
| MySQL sample setup builder | Generated successfully |
| Syntax and relative local links | Checked during packaging |
| Selected public-file scan | No hard-coded credentials, original Excel data or user-specific absolute paths found |

The initial tests used Python 3.13. The root
[dependency snapshot](../requirements-tested-py313.txt) records that environment;
the historical module has its own [tested versions](../historical_reproduction/docs/tested_versions.json).

The initial packaging relied on saved November real-data and synthetic MySQL
reports; it did not rerun the original authenticated server. This limitation of
the initial stage does not describe the later isolated MySQL reproduction.

## Public contents and boundaries

The repository includes source code, synthetic fixtures, historical aggregate
figures, summary comparisons and saved validation evidence. The historical module's
public validation JSON omits the event title; numeric checks are unchanged.
Its source manifest contains relative filenames and hashes, without local absolute paths.

Excluded: original historical Excel workbooks, full historical event-level return
tables, database dumps and credentials. Original poster material, industry/Stock
Connect outputs and new FOMC reconciliation remain outside the release.
No causal or abnormal-return claim is made, and the trading calendar and policy
publication times have not been independently verified.

The [public file inventory](public_files.txt) lists 55 tracked files, including
the historical reproduction module. It includes itself and reflects the repository
snapshot used for this documentation update.

## Publication status

The initial workflow and the historical reproduction update have been uploaded to
GitHub. The historical update is recorded in
[commit 09b6f0f](https://github.com/Aileen926/surf-policy-market-analysis/commit/09b6f0f813f526e177e1591cc67a0ef3f008c142).

The repository homepage now presents historical mean returns and cumulative wealth
before the synthetic demos. Both homepage image assets were confirmed loaded during
the repository review. Existing demos, tests and early validation evidence remain
available; they are not superseded by the historical-data module.
