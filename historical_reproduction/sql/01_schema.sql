-- MySQL 8.0+. Dedicated database; existing SURF database is untouched.
CREATE DATABASE IF NOT EXISTS surf_original_reproduction CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE surf_original_reproduction;
CREATE TABLE IF NOT EXISTS raw_events (
 event_id INT PRIMARY KEY, source_row INT NOT NULL, event_type TEXT NOT NULL,
 event_name TEXT NOT NULL, event_date_raw VARCHAR(32) NOT NULL
);
CREATE TABLE IF NOT EXISTS legacy_dates (
 event_id INT PRIMARY KEY, legacy_date DATE NOT NULL, reference_row INT NOT NULL,
 reason TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS raw_returns (
 return_id INT PRIMARY KEY, source_row INT NOT NULL, index_code_raw VARCHAR(16),
 trade_date_raw VARCHAR(40), index_return_raw VARCHAR(64),
 overnight_return_raw VARCHAR(64), intraday_return_raw VARCHAR(64)
);
