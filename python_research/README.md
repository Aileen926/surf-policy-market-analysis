# Python research workflow — refactored for this release

This directory preserves the original workflow's stages: date matching, mean-return
summaries, optional one-sample t-tests and plotting. The scripts were rewritten for
portable paths, explicit input schemas and error detection in December 2026.
They are not verbatim 2025 source files, nor a certified reproduction of the poster.
Source filenames and hashes are listed in `../docs/source_manifest.json`.

## Run a public example

From the repository root after installing `requirements.txt`:

```bash
python python_research/demo.py
```

It uses the invented inputs in `../sql_extension/sample_data/`. Five source records
produce 75 rows; two records remain duplicate candidates. It saves a long-form
window CSV, a daily summary CSV, analysis notes and a PNG under
`python_research/outputs/synthetic_demo/`. The preview in `figures/` is generated
from the same fixture and labelled synthetic.

## Individual stages

```bash
python python_research/scripts/match_windows.py \
  --events sql_extension/sample_data/events.csv \
  --returns sql_extension/sample_data/index_returns.csv \
  --output python_research/outputs/windows.csv

python python_research/scripts/analyze_returns.py \
  --input python_research/outputs/windows.csv \
  --output-dir python_research/outputs/analysis --synthetic
```

Use `--synthetic` only for synthetic inputs. Add `--naive-tests` only when you want
unadjusted one-sample t-test diagnostics. No significance stars or policy-effect
claims are generated. Even small p-values are not corrected for overlapping events,
duplicate candidates or multiple testing. Real-event conclusions need a separate
statistical design and review.

## CSV interface

- Events: `event_type_raw`, `event_name_raw`, `event_date_raw` (YYYYMMDD).
- Market: `index_code_raw` (text `000001`), `trade_date_raw` (YYYY-MM-DD, optionally
  followed by the source's midnight timestamp), `index_return_raw` in percent units.
- Output: one source-record/offset pair per row; decimal `index_return`.

Do not put private inputs into the repository. The original Excel-based MySQL
import is documented separately in `../sql_extension/README.md`. This matcher
requires complete windows and fails on missing coverage or duplicate market dates;
it never silently discards an event. MySQL's output instead retains missing-match
statuses, which the independent validator checks before declaring success.

## Changes from the earlier scripts

| Earlier behavior | Release behavior |
|---|---|
| Hard-coded local filenames and industry input | CLI paths; index-only documented CSV schema |
| Some invalid/out-of-range events skipped | Explicit error; no silent sample loss |
| t-test loop could include metadata columns | Uses only validated numeric window returns |
| Missing columns silently skipped in interval sums | Requires all 15 offsets for every source record |
| Summed returns labelled cumulative | Mean of per-event compounded simple returns |
| Compounded daily mean-return path | Compound within each event, then average paths |
| A separate graph used hard-coded numbers | Every plotted value comes from the supplied CSV |

These changes can alter results. The old poster's charts are not included as
verified evidence. No claim is made that the revised statistics resolve the
original research's identification or industry problems.
