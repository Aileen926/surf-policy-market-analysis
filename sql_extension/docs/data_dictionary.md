# Data dictionary

## Main output: `event_window_returns`

Grain: one meeting **source record** × relative trading day. Current v1 is a single
index, `000001`. The database key to check is `(event_id, relative_day)`; independent
validation uses `(event_source_file, event_source_sheet, event_source_row, relative_day)`
so it does not assume auto-increment IDs equal source row numbers.

| Field | Meaning |
|---|---|
| `event_id` | Imported source record ID; not a verified unique economic event |
| `event_type`, `event_name` | Trimmed source labels |
| `event_date` | Parsed date as recorded in source |
| `event_source_*` | Source file, sheet, Excel row number and SHA-256 |
| `same_type_date_count` | Number of source records with the same type/date; >1 is a review flag |
| `index_code` | Text identifier preserving leading zeroes |
| `anchor_trade_date` | T0: first available session on or after the event date |
| `anchor_trade_seq` | T0's one-based position in the observed calendar |
| `shift_calendar_days` | Natural days from recorded meeting date to T0 |
| `anchor_status` | `same_day`, `shifted_forward`, or a coverage/date error |
| `relative_day` | Integer -7 through +7, inclusive |
| `trade_seq`, `trade_date` | Position and date at the target offset |
| `return_id` | Imported index-return source record ID |
| `index_return` | Decimal return; 0.01 means 1%, not an abnormal return |
| `return_source_*` | Return source file, sheet, row and SHA-256 |
| `match_status` | `matched`, `no_anchor`, `event_before_calendar`, `outside_calendar`, or `missing_return` |

## Supporting objects

`raw_policy_events` and `raw_index_returns` retain source text and JSON provenance.
`clean_policy_events` parses dates and flags duplicate candidates.
`clean_index_returns` parses dates, preserves index codes and converts return units.
`trading_calendar` sequences available sessions; `event_offsets` supplies 15 integers;
`event_anchors` maps source events to T0.

In the 75-row CSV/MySQL synthetic demo, `source_row` is the CSV line number (header on line 1),
`source_sheet` is `synthetic_csv`, and all observations are fictional.
