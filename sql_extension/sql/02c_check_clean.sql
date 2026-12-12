USE surf_sql_extension;

-- C1. Event dates parsed and source records retained.
SELECT COUNT(*) AS row_count, MIN(event_date) AS first_event_date,
 MAX(event_date) AS last_event_date,
 SUM(event_date IS NULL) AS missing_date,
 SUM(same_type_date_count > 1) AS candidate_duplicate_rows
FROM clean_policy_events;
SHOW WARNINGS;

-- C2. Index data coverage and parsed fields.
SELECT COUNT(*) AS row_count, COUNT(DISTINCT trade_date) AS unique_dates,
 MIN(trade_date) AS first_trade_date, MAX(trade_date) AS last_trade_date,
 SUM(trade_date IS NULL) AS missing_date,
 SUM(index_return IS NULL) AS missing_return,
 COUNT(DISTINCT index_code) AS unique_index_codes
FROM clean_index_returns;
SHOW WARNINGS;

-- C3. Date-format round trip: both expected 0. An invalid date may raise an
-- error instead on MySQL 8.0.46: stop and inspect it, do not ignore the error.
SELECT 'event_date_roundtrip' AS check_name, COUNT(*) AS issue_count
FROM clean_policy_events c JOIN raw_policy_events r ON c.event_id = r.raw_id
WHERE c.event_date IS NULL
 OR DATE_FORMAT(c.event_date, '%Y%m%d') <> TRIM(r.event_date_raw)
UNION ALL
SELECT 'trade_date_roundtrip', COUNT(*)
FROM clean_index_returns c JOIN raw_index_returns r ON c.return_id = r.raw_id
WHERE c.trade_date IS NULL
 OR DATE_FORMAT(c.trade_date, '%Y-%m-%d') <> LEFT(TRIM(r.trade_date_raw), 10);

-- C4. Compare source and clean data side by side.
SELECT r.source_row, r.trade_date_raw, c.trade_date,
 r.index_code_raw, c.index_code,
 r.index_return_raw, c.index_return
FROM raw_index_returns r
JOIN clean_index_returns c ON r.raw_id = c.return_id
ORDER BY r.source_row LIMIT 5;

-- C5. Review candidate event duplicates without discarding them.
SELECT event_id, source_row, event_type, event_date,
 event_name, same_type_date_count
FROM clean_policy_events
WHERE same_type_date_count > 1
ORDER BY event_date, source_row;
