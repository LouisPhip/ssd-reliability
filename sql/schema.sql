CREATE TABLE IF NOT EXISTS ssd_drive_days (
    date DATE NOT NULL,
    serial_number TEXT NOT NULL,
    model TEXT NOT NULL,
    failure SMALLINT NOT NULL CHECK (failure IN (0, 1)),
    PRIMARY KEY (date, model, serial_number)
);