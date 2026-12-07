CREATE OR REPLACE VIEW ssd_quarterly_reliability AS
SELECT
    DATE_TRUNC('quarter', date::timestamp)::date AS quarter_start,
    model,
    COUNT(DISTINCT serial_number) AS unique_drives,
    COUNT(*) AS drive_days,
    SUM(failure) AS failures,
    ROUND(1000.0 * SUM(failure) / COUNT(*), 3) AS failures_per_1000_drive_days
FROM ssd_drive_days
GROUP BY 1, 2;