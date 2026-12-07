import csv
from datetime import date, timedelta

start = date(2022, 10, 1)
end = date(2023, 1, 1)
expected_dates = {
    (start + timedelta(days=offset)).isoformat()
    for offset in range((end - start).days)
}

observed_dates = set()
drive_days = set()

with open("data/ssd_drive_days_clean.csv", newline="", encoding="utf-8") as input_file:
    rows = csv.DictReader(input_file)
    required_columns = {"date", "serial_number", "model", "failure"}

    if not required_columns.issubset(rows.fieldnames or []):
        raise SystemExit("FAIL: Required columns are missing.")

    for row in rows:
        if any(not row[column] or not row[column].strip() for column in required_columns):
            raise SystemExit(f"FAIL: Missing value on line {rows.line_num}.")

        if row["failure"] not in {"0", "1"}:
            raise SystemExit(f"FAIL: Invalid failure flag on line {rows.line_num}.")

        drive_day = (row["date"], row["model"], row["serial_number"])
        if drive_day in drive_days:
            raise SystemExit(f"FAIL: Duplicate drive-day on line {rows.line_num}.")

        drive_days.add(drive_day)
        observed_dates.add(row["date"])

# in the backblaze Q4 2022 archive the dec 10 file repeats
# the dec 11 records for the four SSD models and fields we use
known_missing_dates = {"2022-12-10"}

missing = expected_dates - observed_dates
unexpected = observed_dates - expected_dates
unexplained_missing = missing - known_missing_dates

if unexplained_missing or unexpected:
    raise SystemExit(
        f"FAIL: Unexplained missing dates: {sorted(unexplained_missing)}. "
        f"Unexpected dates: {sorted(unexpected)}."
    )

if missing:
    print(f"WARN: Known source gap: {', '.join(sorted(missing))}.")

print(f"PASS: {len(observed_dates)} of {len(expected_dates)} dates observed.")
print(f"PASS: {len(drive_days):,} unique drive-days with valid failure flags.")