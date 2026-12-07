CREATE TABLE IF NOT EXISTS ingested_quarters (
    quarter_start DATE PRIMARY KEY,
    drive_days BIGINT NOT NULL CHECK (drive_days > 0),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);