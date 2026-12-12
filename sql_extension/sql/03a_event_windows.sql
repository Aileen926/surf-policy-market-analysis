-- Step 3: run each numbered block in the root Workbench connection.
-- Input prerequisite: Step 2 checks pass, including unique index/date pairs.
-- Calendar is inferred from available Shanghai Composite data, not independently
-- verified exchange sessions. T0 uses the recorded meeting date, not release time.
USE surf_sql_extension;

-- 1. Number the available trading dates for index 000001.
CREATE OR REPLACE SQL SECURITY INVOKER VIEW trading_calendar AS
SELECT index_code, trade_date,
 CAST(ROW_NUMBER() OVER (ORDER BY trade_date) AS SIGNED) AS trade_seq
FROM clean_index_returns
WHERE index_code = '000001';

SELECT * FROM trading_calendar ORDER BY trade_seq LIMIT 10;

-- 2. Fixed 15 offsets: these survive even if a calendar date or return is absent.
CREATE OR REPLACE SQL SECURITY INVOKER VIEW event_offsets AS
SELECT -7 AS relative_day UNION ALL SELECT -6 UNION ALL SELECT -5
UNION ALL SELECT -4 UNION ALL SELECT -3 UNION ALL SELECT -2
UNION ALL SELECT -1 UNION ALL SELECT 0 UNION ALL SELECT 1
UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4
UNION ALL SELECT 5 UNION ALL SELECT 6 UNION ALL SELECT 7;

SELECT * FROM event_offsets ORDER BY relative_day;

-- 3. T0 = earliest available trading date on or after the event date.
-- LEFT JOIN keeps events even if no suitable date exists.
CREATE OR REPLACE SQL SECURITY INVOKER VIEW event_anchors AS
SELECT e.event_id, e.event_type, e.event_name, e.event_date,
 e.source_file AS event_source_file, e.source_sheet AS event_source_sheet,
 e.source_row AS event_source_row, e.source_sha256 AS event_source_sha256,
 e.same_type_date_count,
 '000001' AS index_code,
 c.trade_date AS anchor_trade_date, c.trade_seq AS anchor_trade_seq,
 DATEDIFF(c.trade_date, e.event_date) AS shift_calendar_days,
 CASE
   WHEN e.event_date IS NULL THEN 'missing_event_date'
   WHEN e.event_date < (SELECT MIN(trade_date) FROM trading_calendar)
     THEN 'event_before_calendar'
   WHEN c.trade_date IS NULL THEN 'no_future_trading_date'
   WHEN c.trade_date = e.event_date THEN 'same_day'
   ELSE 'shifted_forward'
 END AS anchor_status
FROM clean_policy_events e
LEFT JOIN trading_calendar c
 ON c.trade_date = (
   SELECT MIN(c2.trade_date) FROM trading_calendar c2
   WHERE c2.trade_date >= e.event_date
 );

SELECT event_id, event_date, anchor_trade_date, shift_calendar_days, anchor_status
FROM event_anchors ORDER BY event_source_row LIMIT 10;

-- 4. One row per source-event record and offset. Preserve incomplete matches.
CREATE OR REPLACE SQL SECURITY INVOKER VIEW event_window_returns AS
SELECT a.event_id, a.event_type, a.event_name, a.event_date,
 a.event_source_file, a.event_source_sheet, a.event_source_row,
 a.event_source_sha256, a.same_type_date_count,
 a.index_code, a.anchor_trade_date, a.anchor_trade_seq,
 a.shift_calendar_days, a.anchor_status,
 o.relative_day, c.trade_seq, c.trade_date,
 r.return_id, r.index_return,
 r.source_file AS return_source_file, r.source_sheet AS return_source_sheet,
 r.source_row AS return_source_row, r.source_sha256 AS return_source_sha256,
 CASE
   WHEN a.anchor_trade_seq IS NULL THEN 'no_anchor'
   WHEN a.anchor_status = 'event_before_calendar' THEN 'event_before_calendar'
   WHEN c.trade_date IS NULL THEN 'outside_calendar'
   WHEN r.return_id IS NULL OR r.index_return IS NULL THEN 'missing_return'
   ELSE 'matched'
 END AS match_status
FROM event_anchors a
CROSS JOIN event_offsets o
LEFT JOIN trading_calendar c
 ON c.trade_seq = a.anchor_trade_seq + o.relative_day
 AND c.index_code = a.index_code
LEFT JOIN clean_index_returns r
 ON r.index_code = a.index_code AND r.trade_date = c.trade_date;
