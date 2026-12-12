# Project scope, attribution and evidence

## Timeline and contribution

The 2025 SURF team project examined Chinese and U.S. policy events and financial
markets. The supplied portfolio description credits the author with collecting
FOMC material, while teammates collected Chinese policy-meeting records. Original
role: Data Analyst & Team Leader. Individual authorship of every historical script
is not independently established by this release.

The November 2026 independent extension adds MySQL raw tables, quality checks,
normalization, trading-day joins and Python reconciliation. December release work
refactors the Python research stages and packages reproducible examples. Do not
backdate new release code to the 2025 team project or describe all team data as
individually collected. AI-assisted code preparation should not be confused with
having written every line unaided; explain the matching rules and checks in interviews.

## Three distinct runs

| Run | Events / dates / output | Status and meaning |
|---|---|---|
| Original research data, MySQL | 157 / 6543 / 2355 | Saved November report PASS; private inputs/output excluded |
| Synthetic MySQL pipeline | 5 / 34 / 75 | Saved November report PASS; synthetic CSV fixture included |
| Fast SQLite demo | 3 / 20 / 45 | Rerun for this release; same window SQL adapted, one intentional error caught |

The Python research demo uses the 5/34 synthetic fixture and also produces 75 rows.
Its plots and optional naive t-tests are examples, not results of the 2025 research.

## Interpretation limits

- Source records are not verified independent meetings: 4 duplicate candidate
  groups (8 records) in the original run remain unresolved.
- Available index dates define the calendar. Python/SQL agreement cannot prove
  there are no missing sessions in both inputs.
- Meeting date is not necessarily announcement date/time; no release-time correction.
- Overlapping windows and duplicate reports affect inference; naive unadjusted
  t-tests are not evidence of causality or robust significance.
- Observed returns are not AAR/CAR without an expected-return model.
- Industry heterogeneity, Stock Connect comparisons and FOMC reconciliation are
  intentionally excluded pending methodological correction.
- Original poster material is not published here because its event-count,
  industry and inferential claims have not been fully reconciled.

## Resume wording

> Extended a SURF research workflow with MySQL trading-day joins and data quality
> checks, independently validating 2,355 event-window rows in Python and flagging
> duplicate-event candidates.

Identify the extension separately as **Independent SQL Extension | Nov. 2026**.
The public repository demonstrates the workflow with synthetic data; it is not a
public redistribution of the underlying research dataset.
