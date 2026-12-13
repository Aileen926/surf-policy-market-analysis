# Project scope, attribution and evidence

## Timeline and contribution

The 2025 SURF team project examined Chinese and U.S. policy events and financial
markets. The supplied portfolio description credits the author with collecting
FOMC material, while teammates collected Chinese policy-meeting records. Original
role: Data Analyst & Team Leader. Individual authorship of every historical script
is not independently established by this release.

The November 2026 independent extension adds MySQL raw tables, quality checks,
normalization, trading-day joins and Python reconciliation. Initial December
release work refactored Python research stages and packaged synthetic examples.
The subsequent December historical reproduction used the original Chinese-policy
data to reproduce the total, overnight and intraday mean-return and cumulative-wealth
figures with MySQL and independent Python checks.

New extension and release code should not be backdated to the 2025 team project,
and team data should not be described as individually collected. Code preparation
was AI-assisted; the portfolio owner should be able to explain the matching rules,
calculation conventions and validation checks.

## Historical-data reproduction — December 2026

The [historical reproduction module](../historical_reproduction/README.md) contains
the implementation, historical aggregate figures and saved validation evidence.

| Item | Result |
|---|---:|
| Actual SQL engine | MySQL 8.0.46 |
| Chinese policy source records | 157 |
| Daily index observations | 6,543 |
| Window rows per date version | 2,355 |
| Return values compared against legacy Excel tables | 7,065 |
| Mismatches above absolute return tolerance 1e-10 | 0 |
| Daily mean and legacy cumulative-wealth checks | PASS |

Two date versions were run: `legacy` adopts the old matched-return workbooks'
dates, while `source` retains the event-input workbook's dates. One report is
dated 2012-11-08 in the legacy tables and 2012-11-15 in the event input.
The reproduction records this difference rather than adjudicating the historical
publication date. Identity mapping accounts for different row ordering.

The mean-return figure averages source records at each relative trading day.
The cumulative-wealth figure then compounds those daily means, starting with
wealth 1 before day -7, matching the legacy calculation. It is not the same
quantity as averaging separately compounded event paths.

[Validation report](../historical_reproduction/reports/validation_report.json),
[old-versus-SQL comparison](../historical_reproduction/figures/03_original_vs_sql.png)
and [date sensitivity](../historical_reproduction/reports/date_sensitivity.csv)
document the results. The public module omits source workbooks and historical
event-level returns. Re-running it requires authorized local inputs; a fresh clone
alone cannot reproduce the historical run.

## Three distinct runs

These are the three earlier SQL-related runs, retained separately from the
December historical reproduction above.

| Run | Events / dates / output rows | Status and meaning |
|---|---|---|
| Original research data, MySQL | 157 / 6543 / 2355 | Saved November report PASS; historical event-level inputs/output excluded |
| Synthetic MySQL pipeline | 5 / 34 / 75 | Saved November report PASS; synthetic CSV fixture included |
| Fast SQLite demo | 3 / 20 / 45 | Rerun during initial release preparation; one intentional error caught |

The Python research demo uses the 5/34 synthetic fixture and also produces 75 rows.
Its plots and optional naive t-tests are examples, not historical research findings.
These demos remain runnable without the original research workbooks. SQLite
compatibility testing is not a substitute for testing MySQL-specific behavior.

## Interpretation limits

- Source records are not verified independent meetings: 4 duplicate candidate
  groups (8 records) in the original run remain unresolved and are retained.
- Available index dates define the calendar. Python/SQL agreement cannot prove
  there are no missing sessions in both inputs.
- Meeting date is not necessarily announcement date/time; no release-time correction.
- Overlapping windows and duplicate reports affect inference; naive unadjusted
  t-tests are not evidence of causality or robust significance.
- Observed returns are not AAR/CAR without an expected-return model.
- Historical figure reproduction does not verify every old significance table
  or every conclusion in the original poster.
- Industry heterogeneity, Stock Connect comparisons and FOMC reconciliation remain
  outside this release.
- The underlying research dataset is not redistributed; its redistribution rights
  have not been established.

## Resume wording

> Extended a SURF workflow with MySQL trading-day joins and Python validation,
> reproducing three historical return series across 2,355 event-window rows and
> reconciling 7,065 return values with legacy outputs.

Identify the new work separately as **Independent SQL Extension | Nov.–Dec. 2026**.
The public repository now contains historical aggregate reproduction results
alongside runnable synthetic demonstrations. It does not distribute the underlying
historical research dataset.
