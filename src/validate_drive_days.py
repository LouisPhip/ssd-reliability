import argparse
import csv
from datetime import date, timedelta

parser = argparse.ArgumentParser(description="Validate a quarter of SSD drive-days.")
parser.add_argument("--csv", default="data/ssd_drive_days_clean.csv")
parser.add_argument("--year", type=int, default=2022)
parser.add_argument("--quarter", type=int, choices=[1, 2, 3, 4], default=4)
args = parser.parse_args()

start = date(args.year, 3 * (args.quarter - 1) + 1, 1)
if args.quarter == 4:
    end = date(args.year + 1, 1, 1)
else:
    end = date(args.year, start.month + 3, 1)

expected_dates = {
    (start + timedelta(days=offset)).isoformat()
    for offset in range((end - start).days)
}
known_missing_dates = {"2022-12-10"} if (args.year, args.quarter) == (2022, 4) else set()
required_columns = {"date", "serial_number", "model", "failure"}
observed_dates = set()
drive_days = set()

with open(args.csv, newline="", encoding="utf-8") as input_file:
    rows = csv.DictReader(input_file)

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