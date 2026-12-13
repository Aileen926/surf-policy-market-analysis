USE surf_original_reproduction;
-- Keep original dates and legacy dates side by side. Neither overwrites the other.
CREATE OR REPLACE VIEW clean_events AS
SELECT e.*, STR_TO_DATE(e.event_date_raw,'%Y%m%d') AS source_event_date,
 l.legacy_date, l.reference_row,
 COUNT(*) OVER (PARTITION BY e.event_type,l.legacy_date) AS same_type_date_count
FROM raw_events e JOIN legacy_dates l ON e.event_id=l.event_id;
-- Source daily return is percentage points; overnight/intraday already decimals.
CREATE OR REPLACE VIEW clean_returns AS
SELECT return_id, source_row, TRIM(index_code_raw) AS index_code,
 STR_TO_DATE(LEFT(trade_date_raw,10),'%Y-%m-%d') AS trade_date,
 CAST(index_return_raw AS DECIMAL(28,18))/100 AS index_return,
 CAST(overnight_return_raw AS DECIMAL(28,18)) AS overnight_return,
 CAST(intraday_return_raw AS DECIMAL(28,18)) AS intraday_return
FROM raw_returns;
CREATE OR REPLACE VIEW trading_calendar AS
SELECT *, CAST(ROW_NUMBER() OVER (ORDER BY trade_date) AS SIGNED) AS trade_seq
FROM clean_returns WHERE index_code='000001';
CREATE OR REPLACE VIEW offsets AS
SELECT -7 AS relative_day UNION ALL SELECT -6 UNION ALL SELECT -5 UNION ALL SELECT -4
UNION ALL SELECT -3 UNION ALL SELECT -2 UNION ALL SELECT -1 UNION ALL SELECT 0
UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4
UNION ALL SELECT 5 UNION ALL SELECT 6 UNION ALL SELECT 7;
CREATE OR REPLACE VIEW event_versions AS
SELECT event_id,event_type,event_name,source_row,source_event_date,legacy_date,same_type_date_count,
 'legacy' AS date_mode,legacy_date AS event_date FROM clean_events
UNION ALL
SELECT event_id,event_type,event_name,source_row,source_event_date,legacy_date,same_type_date_count,
 'source' AS date_mode,source_event_date AS event_date FROM clean_events;
CREATE OR REPLACE VIEW anchors AS
SELECT e.*, c.trade_seq AS anchor_seq,c.trade_date AS anchor_trade_date
FROM event_versions e LEFT JOIN trading_calendar c
 ON c.trade_date=(SELECT MIN(c2.trade_date) FROM trading_calendar c2 WHERE c2.trade_date>=e.event_date);
CREATE OR REPLACE VIEW event_windows AS
SELECT a.*,o.relative_day,c.trade_date,c.return_id,c.source_row AS return_source_row,
 c.index_return,c.overnight_return,c.intraday_return,
 CASE WHEN a.anchor_seq IS NULL THEN 'no_anchor'
 WHEN a.event_date<(SELECT MIN(trade_date) FROM trading_calendar) THEN 'before_calendar'
 WHEN c.trade_date IS NULL THEN 'outside_calendar'
 WHEN c.index_return IS NULL OR c.overnight_return IS NULL OR c.intraday_return IS NULL THEN 'missing_return'
 ELSE 'matched' END AS match_status
FROM anchors a CROSS JOIN offsets o LEFT JOIN trading_calendar c
 ON c.trade_seq=a.anchor_seq+o.relative_day;
CREATE OR REPLACE VIEW daily_summary AS
SELECT date_mode,relative_day,COUNT(*) AS n,
 AVG(index_return) AS index_mean,AVG(overnight_return) AS overnight_mean,AVG(intraday_return) AS intraday_mean,
 STDDEV_SAMP(index_return) AS index_sd,STDDEV_SAMP(overnight_return) AS overnight_sd,STDDEV_SAMP(intraday_return) AS intraday_sd
FROM event_windows GROUP BY date_mode,relative_day;
-- Legacy figure: compound the daily cross-event means; initial wealth=1 before T-7.
CREATE OR REPLACE VIEW legacy_cumulative AS
SELECT *,
 EXP(SUM(LN(1+index_mean)) OVER(PARTITION BY date_mode ORDER BY relative_day)) AS index_wealth,
 EXP(SUM(LN(1+overnight_mean)) OVER(PARTITION BY date_mode ORDER BY relative_day)) AS overnight_wealth,
 EXP(SUM(LN(1+intraday_mean)) OVER(PARTITION BY date_mode ORDER BY relative_day)) AS intraday_wealth
FROM daily_summary;
