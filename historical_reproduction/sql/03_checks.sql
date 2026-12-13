USE surf_original_reproduction;
SELECT COUNT(*) AS events FROM raw_events;
SELECT COUNT(*) AS market_rows FROM raw_returns;
SELECT index_code,trade_date,COUNT(*) AS n FROM clean_returns GROUP BY index_code,trade_date HAVING COUNT(*)<>1;
SELECT event_id,event_name,source_event_date,legacy_date FROM clean_events WHERE source_event_date<>legacy_date;
SELECT date_mode,COUNT(*) AS window_rows,SUM(match_status<>'matched') AS incomplete_rows FROM event_windows GROUP BY date_mode;
SELECT date_mode,event_id,relative_day,COUNT(*) AS n FROM event_windows GROUP BY date_mode,event_id,relative_day HAVING COUNT(*)<>1;
SELECT * FROM legacy_cumulative ORDER BY date_mode,relative_day;
