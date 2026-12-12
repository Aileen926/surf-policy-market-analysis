USE surf_sql_extension;

-- D1. Expected: 6543, 1, 6543.
SELECT COUNT(*) AS calendar_rows, MIN(trade_seq) AS first_seq,
 MAX(trade_seq) AS last_seq FROM trading_calendar;

-- D2. Expected: same_day 144; shifted_forward 13. No other statuses.
SELECT anchor_status, COUNT(*) AS event_count
FROM event_anchors GROUP BY anchor_status ORDER BY anchor_status;

-- D3. Expected: 2355 rows, 157 source events, 2355 matched, 0 missing.
-- Total row count alone is NOT evidence of complete matching (offsets are fixed).
SELECT COUNT(*) AS total_rows, COUNT(DISTINCT event_id) AS source_events,
 SUM(match_status = 'matched') AS matched_rows,
 SUM(trade_date IS NULL) AS missing_trade_dates,
 SUM(index_return IS NULL) AS missing_returns
FROM event_window_returns;

-- D4. Per-event completeness: expected no rows.
SELECT event_id, COUNT(*) AS window_rows,
 COUNT(DISTINCT relative_day) AS distinct_offsets,
 MIN(relative_day) AS first_offset, MAX(relative_day) AS last_offset,
 COUNT(DISTINCT trade_date) AS distinct_dates,
 SUM(match_status <> 'matched') AS unmatched_rows
FROM event_window_returns
GROUP BY event_id
HAVING COUNT(*) <> 15 OR COUNT(DISTINCT relative_day) <> 15
 OR MIN(relative_day) <> -7 OR MAX(relative_day) <> 7
 OR COUNT(DISTINCT trade_date) <> 15 OR SUM(match_status <> 'matched') <> 0;

-- D5. Unique event/offset keys: expected no rows.
SELECT event_id, relative_day, COUNT(*) AS row_count
FROM event_window_returns GROUP BY event_id, relative_day
HAVING COUNT(*) > 1;

-- D6. All 15 offsets should have 157 rows each.
SELECT relative_day, COUNT(*) AS row_count
FROM event_window_returns GROUP BY relative_day ORDER BY relative_day;

-- D7. Examine shifted events; expected 13 rows. Shifts are CALENDAR days.
SELECT event_id, event_date, anchor_trade_date, shift_calendar_days
FROM event_anchors WHERE anchor_status = 'shifted_forward'
ORDER BY event_date, event_id;

-- D8. Weekend example: 2011-10-15 -> T0 2011-10-17; expected 15 rows.
SELECT event_id, event_date, anchor_trade_date, relative_day,
 trade_date, index_return, match_status
FROM event_window_returns WHERE event_date = '2011-10-15'
ORDER BY event_id, relative_day;

-- D9. Full-window example on an original trading date: expected 15 rows.
SELECT event_id, event_date, anchor_trade_date, relative_day,
 trade_date, index_return, match_status
FROM event_window_returns WHERE event_date = '2009-09-15'
ORDER BY event_id, relative_day;

-- D10. T0 must be >= event date, with no available trading date in between.
-- Expected no rows. This checks the date inequality separately from window size.
SELECT a.event_id, a.event_date, a.anchor_trade_date
FROM event_anchors a
WHERE a.anchor_trade_date IS NULL OR a.anchor_trade_date < a.event_date
 OR EXISTS (
  SELECT 1 FROM trading_calendar c
  WHERE c.trade_date >= a.event_date AND c.trade_date < a.anchor_trade_date
 );

-- D11. T0 rows and ordinal arithmetic: expected 0.
SELECT COUNT(*) AS inconsistent_rows FROM event_window_returns
WHERE trade_seq IS NULL OR anchor_trade_seq IS NULL
 OR trade_seq - anchor_trade_seq <> relative_day
 OR (relative_day = 0 AND trade_date <> anchor_trade_date);

-- D12. Data gaps or out-of-range windows must remain visible: expected no rows.
SELECT event_id, relative_day, match_status
FROM event_window_returns WHERE match_status <> 'matched'
ORDER BY event_id, relative_day;
