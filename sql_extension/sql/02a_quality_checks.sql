-- Run each numbered query separately. Do not run 02b until checks are reviewed.
USE surf_sql_extension;

-- A1. Required event fields: expected 157 rows and zero missing fields.
SELECT COUNT(*) AS total_rows,
 SUM(NULLIF(TRIM(event_type_raw), '') IS NULL) AS missing_type,
 SUM(NULLIF(TRIM(event_name_raw), '') IS NULL) AS missing_name,
 SUM(NULLIF(TRIM(event_date_raw), '') IS NULL) AS missing_date
FROM raw_policy_events;

-- A2. Expected: 6543 rows; required fields 0 missing; optional returns 1 each.
SELECT COUNT(*) AS total_rows,
 SUM(NULLIF(TRIM(index_code_raw), '') IS NULL) AS missing_code,
 SUM(NULLIF(TRIM(trade_date_raw), '') IS NULL) AS missing_date,
 SUM(NULLIF(TRIM(index_return_raw), '') IS NULL) AS missing_index_return,
 SUM(NULLIF(TRIM(overnight_return_raw), '') IS NULL) AS missing_overnight,
 SUM(NULLIF(TRIM(intraday_return_raw), '') IS NULL) AS missing_intraday
FROM raw_index_returns;

-- A3. Format checks only, not proof of calendar-date validity.
-- Expected 0 in every row. These patterns intentionally target the inspected files.
SELECT 'event_date_shape' AS check_name, COUNT(*) AS issue_count
FROM raw_policy_events
WHERE event_date_raw IS NULL OR TRIM(event_date_raw) NOT REGEXP '^[0-9]{8}$'
UNION ALL
SELECT 'trade_date_shape', COUNT(*) FROM raw_index_returns
WHERE trade_date_raw IS NULL OR TRIM(trade_date_raw) NOT REGEXP
 '^[0-9]{4}-[0-9]{2}-[0-9]{2}(T00:00:00)?$'
UNION ALL
SELECT 'index_code_shape', COUNT(*) FROM raw_index_returns
WHERE index_code_raw IS NULL OR TRIM(index_code_raw) NOT REGEXP '^[0-9]{6}$'
UNION ALL
SELECT 'index_return_number', COUNT(*) FROM raw_index_returns
WHERE index_return_raw IS NULL OR TRIM(index_return_raw) NOT REGEXP
 '^[+-]?[0-9]+([.][0-9]+)?$';

-- A4. Same type + same date = review candidates, not automatic deletions.
-- Expected four groups, two source records per group.
SELECT TRIM(event_type_raw) AS event_type,
 TRIM(event_date_raw) AS event_date_raw, COUNT(*) AS record_count,
 GROUP_CONCAT(source_row ORDER BY source_row) AS excel_rows
FROM raw_policy_events
GROUP BY TRIM(event_type_raw), TRIM(event_date_raw)
HAVING COUNT(*) > 1
ORDER BY event_date_raw;

-- A5. Entire selected event record repeated: expected no rows.
SELECT TRIM(event_type_raw) AS event_type, TRIM(event_name_raw) AS event_name,
 TRIM(event_date_raw) AS event_date_raw, COUNT(*) AS record_count
FROM raw_policy_events
GROUP BY TRIM(event_type_raw), TRIM(event_name_raw), TRIM(event_date_raw)
HAVING COUNT(*) > 1;

-- A6. Index + normalized date text duplicates: expected no rows.
SELECT TRIM(index_code_raw) AS index_code,
 LEFT(TRIM(trade_date_raw), 10) AS trade_date_text, COUNT(*) AS record_count
FROM raw_index_returns
GROUP BY TRIM(index_code_raw), LEFT(TRIM(trade_date_raw), 10)
HAVING COUNT(*) > 1;
