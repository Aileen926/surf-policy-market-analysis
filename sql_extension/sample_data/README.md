# Synthetic sample — not historical observations

All events and return values in this folder were invented for a software demo.
The code `000001` is retained solely to exercise the same single-index pipeline;
these numbers are **not** Shanghai Composite historical returns.

- `events.csv`: 5 fictional source records. Two reports on 2026-01-20 are
  deliberately marked as duplicate candidates, not automatically removed.
- `index_returns.csv`: 34 invented trading sessions, with mixed date strings and
  returns expressed in percentage units. Weekends and 2026-01-19 are excluded.
  This is an artificial calendar, not an exchange holiday calendar.
- `expected_event_windows.csv`: 75 reference rows calculated in Python from these
  CSVs, **not an export from MySQL**. It illustrates the output schema and values.

Expected anchors: 3 same-day records and 2 shifted records. The artificial closure
on January 19 maps to January 20; the Saturday January 24 maps to Monday January 26.
Each record retains all 15 offsets. Two source records are duplicate candidates.
Missing-row/date/unit/lineage error detection is tested in `tests/test_validation.py`.

The public demo loads these CSV values into the raw schema, then runs the same
`02b_clean_views.sql` and `03a_event_windows.sql` used for the original research.
