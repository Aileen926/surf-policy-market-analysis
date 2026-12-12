-- SURF independent SQL extension: run each block separately in MySQL Workbench.
-- 1. Confirm the connected database server version.
SELECT VERSION() AS mysql_version;

-- 2. Create the project database (does not delete an existing database).
CREATE DATABASE IF NOT EXISTS surf_sql_extension
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

-- 3. Select the project database for this query session.
USE surf_sql_extension;

-- 4. Verify the selected database and connection.
SELECT
    DATABASE() AS current_database,
    VERSION() AS mysql_version,
    1 + 1 AS connection_test;
