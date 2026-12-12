USE surf_sql_extension;

-- Raw = source values before analytical cleaning.
-- TEXT preserves mixed date representations and return units for later SQL cleaning.
CREATE TABLE IF NOT EXISTS raw_policy_events (
    raw_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    source_file VARCHAR(255) NOT NULL,
    source_sheet VARCHAR(100) NOT NULL,
    source_row INT NOT NULL,
    source_sha256 CHAR(64) NOT NULL,
    event_type_raw TEXT,
    event_name_raw TEXT,
    event_date_raw TEXT,
    source_values_json JSON NOT NULL,
    UNIQUE KEY uq_event_source (source_file, source_sheet, source_row)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS raw_index_returns (
    raw_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    source_file VARCHAR(255) NOT NULL,
    source_sheet VARCHAR(100) NOT NULL,
    source_row INT NOT NULL,
    source_sha256 CHAR(64) NOT NULL,
    index_code_raw TEXT,
    trade_date_raw TEXT,
    close_index_raw TEXT,
    index_return_raw TEXT,
    overnight_return_raw TEXT,
    intraday_return_raw TEXT,
    source_values_json JSON NOT NULL,
    UNIQUE KEY uq_return_source (source_file, source_sheet, source_row)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

SHOW TABLES;
