# SURF: Policy Events and Financial-Market Data

A Python research workflow and an independent MySQL extension for preparing and
validating policy-event trading-day windows.

- **2025 team SURF project:** policy-document collection, Python event-date matching,
  descriptive return analysis and research presentation.
- **November 2026 independent extension:** MySQL cleaning, trading-day joins and
  independent Python verification.
- **December 2026 release preparation:** portable scripts and synthetic demos.
  The Python research scripts here are refactored from the original workflow;
  they are not claimed to reproduce every figure or conclusion in the 2025 poster.

The original project studied Chinese and U.S. policy events. This public release
focuses on **Chinese meeting-source records and Shanghai Composite Index returns**.
The author collected FOMC material in the team study; Chinese meeting records were
collected by teammates. Team source data and unverified sector conclusions are not
redistributed. See [project scope and attribution](docs/project_summary.md).

## Historical-data reproduction (December 2026)

The Chinese-policy total, overnight and intraday return figures were reproduced
using **MySQL 8.0.46**, followed by independent Python validation against the
original Excel return tables. This is a historical-data run, separate from the
synthetic demos below.

- 157 source-event records; 6,543 daily index observations.
- 2,355 window rows in each date version; **7,065 return values compared**.
- **0 discrepancies** above an absolute return tolerance of `1e-10`.
- Daily means and the legacy cumulative-wealth calculation also match.

![Historical mean returns](historical_reproduction/figures/01_return_trends.png)

![Historical cumulative wealth](historical_reproduction/figures/02_cumulative_wealth.png)

[Reproduction code, method and saved results](historical_reproduction/README.md)
 · [Validation evidence](historical_reproduction/reports/validation_report.json)
 · [Original versus SQL comparison](historical_reproduction/figures/03_original_vs_sql.png)

The reproduction explicitly uses the legacy event-date convention. One report
is dated 2012-11-08 in the old return tables and 2012-11-15 in the event input;
both versions were run and their differences retained. This does not adjudicate
the correct historical publication date. Duplicate candidate source records remain.
Returns are observed index returns, not model-adjusted abnormal returns or causal estimates.
Source workbooks are not distributed; this historical workflow requires authorized local inputs.
The no-data-required demos below remain available.

## Synthetic demos — no MySQL account needed

Requires Python 3.10+ with SQLite window functions; tested with Python 3.13.
The resolved Python 3.13 test environment is recorded in `requirements-tested-py313.txt`.
Run from the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python sql_extension/demo.py
python python_research/demo.py
```

The first command runs the actual window SQL through a small SQLite compatibility
layer on fictional Excel inputs: **45 rows, 0 discrepancies**, followed by an
intentional one-value error that the validator must catch. This is not a MySQL
engine test and does not exercise the MySQL raw import/cleaning stage.

The second runs Python matching, exploratory statistics and plotting on a separate
5-record synthetic fixture: **75 window rows**. Outputs go to
`python_research/outputs/synthetic_demo/` and are ignored by Git.
Optional t-tests are demonstrated only as unadjusted teaching diagnostics.

[View the synthetic demo chart](python_research/figures/synthetic_return_summary.png).
It uses invented returns and is not a historical research finding.

## Earlier SQL validation (November 2026)

The saved original MySQL 8.0.46 run on November 16, 2026 contains:

| Item | Count |
|---|---:|
| Meeting source records | 157 |
| Daily index observations | 6,543 |
| Event-window rows | 2,355 |
| Same-day / shifted T0 records | 144 / 13 |
| Duplicate candidate groups / records | 4 / 8 |
| Python-versus-MySQL discrepancies | 0 at a return tolerance of 1e-12 |

[Original-run summary](sql_extension/docs/validation_summary.json) and
[synthetic MySQL run evidence](sql_extension/docs/synthetic_mysql_validation.json)
are included. Raw research inputs, full row-level outputs and credentials are not.
Passing validation proves consistency under the recorded rules, not causality or
correctness of all source observations.

## Repository map

```text
historical_reproduction/     Historical three-return reproduction and aggregate evidence
python_research/             Refactored matching, statistics and plotting
  scripts/                  CSV-based public interfaces
  figures/                  Explicitly synthetic preview
sql_extension/              Complete MySQL preparation and validation workflow
  sql/                      Raw tables, quality checks, clean views and joins
  scripts/                  Excel importer, independent validator, MySQL demo builder
  sample_data/              Invented CSV inputs and Python reference output
  tests/                    Comparator failure-detection tests
  docs/                     Data dictionary and saved aggregate evidence
docs/                       Scope, provenance, release audit and upload guide
tests/                      Python research checks
```

- [Python workflow and methodological changes](python_research/README.md)
- [Full MySQL workflow and demo instructions](sql_extension/README.md)
- [What was checked and omitted](docs/release_audit.md)
- [GitHub upload guide (中文)](docs/上传说明.md)

## Validation commands

```bash
python -m unittest discover -s tests -v
python -m unittest discover -s sql_extension/tests -v
```

For the separate MySQL-backed synthetic demo, follow `sql_extension/README.md`.
It generates 75 rows, not 45: the fixtures are intentionally different and described
in the [demo comparison](docs/project_summary.md#three-distinct-runs).

## Boundaries

T0 is the first available index date on or after the **recorded meeting date**.
Each source record gets offsets -7 through +7. The calendar is inferred from input
index observations, not independently checked exchange sessions. Publication times,
overlapping windows and unresolved duplicate records limit interpretation. Returns
are observed returns, not abnormal returns; no causal effect or industry
heterogeneity claim is made. FOMC reconstruction and sector corrections are outside
this release. Original-data redistribution rights have not been established.
