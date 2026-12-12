-- Run after reviewing 02a. Use the existing root Workbench connection.
-- Views do not overwrite raw tables. They recalculate when queried.
-- These conversions target the inspected source formats; stop on errors/warnings.
USE surf_sql_extension;

CREATE OR REPLACE SQL SECURITY INVOKER VIEW clean_policy_events AS
SELECT
 raw_id AS event_id,
 source_file, source_sheet, source_row, source_sha256,
 NULLIF(TRIM(event_type_raw), '') AS event_type,
 NULLIF(TRIM(event_name_raw), '') AS event_name,
 STR_TO_DATE(TRIM(event_date_raw), '%Y%m%d') AS event_date,
 COUNT(*) OVER (
   PARTITION BY TRIM(event_type_raw), STR_TO_DATE(TRIM(event_date_raw), '%Y%m%d')
 ) AS same_type_date_count
FROM raw_policy_events;

-- Keep index returns only in v1. Overnight/intraday remain available in raw data.
CREATE OR REPLACE SQL SECURITY INVOKER VIEW clean_index_returns AS
SELECT
 raw_id AS return_id,
 source_file, source_sheet, source_row, source_sha256,
 TRIM(index_code_raw) AS index_code,
 STR_TO_DATE(LEFT(TRIM(trade_date_raw), 10), '%Y-%m-%d') AS trade_date,
 CAST(TRIM(index_return_raw) AS DECIMAL(20,10)) / 100 AS index_return
FROM raw_index_returns;
