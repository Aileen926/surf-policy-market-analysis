USE surf_sql_extension;

-- Expected on the inspected original files: 157 and 6543.
SELECT 'raw_policy_events' AS table_name, COUNT(*) AS row_count
FROM raw_policy_events
UNION ALL
SELECT 'raw_index_returns', COUNT(*) FROM raw_index_returns;

-- Inspect original Excel row numbers and raw values.
SELECT source_row, event_type_raw, event_name_raw, event_date_raw
FROM raw_policy_events ORDER BY source_row LIMIT 5;

SELECT source_row, index_code_raw, trade_date_raw, index_return_raw,
       overnight_return_raw, intraday_return_raw
FROM raw_index_returns ORDER BY source_row LIMIT 5;

-- The original Excel mixes date cells and text dates. This is intentional here.
SELECT source_row, trade_date_raw, index_return_raw
FROM raw_index_returns WHERE source_row BETWEEN 2656 AND 2660
ORDER BY source_row;

-- Source identity is not the same thing as economic-event uniqueness.
SELECT source_file, source_sheet, COUNT(*) AS row_count,
       MIN(source_row) AS first_excel_row, MAX(source_row) AS last_excel_row,
       COUNT(DISTINCT source_sha256) AS file_versions
FROM raw_policy_events GROUP BY source_file, source_sheet;

SELECT source_file, source_sheet, COUNT(*) AS row_count,
       MIN(source_row) AS first_excel_row, MAX(source_row) AS last_excel_row,
       COUNT(DISTINCT source_sha256) AS file_versions
FROM raw_index_returns GROUP BY source_file, source_sheet;
