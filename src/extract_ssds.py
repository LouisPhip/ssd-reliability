import argparse
import csv
from datetime import date, timedelta
from io import TextIOWrapper
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile


SSD_MODELS = {
    "DELLBOSS VD",
    "CT250MX500SSD1",
    "Seagate BarraCuda SSD ZA250CM10002",
    "Seagate BarraCuda 120 SSD ZA250CM10003",
}
COLUMNS = ["date", "serial_number", "model", "failure"]

parser = argparse.ArgumentParser(description="Extract SSD drive-days from a quarterly ZIP.")
parser.add_argument("--year", type=int, default=2022)
parser.add_argument("--quarter", type=int, choices=[1, 2, 3, 4], default=4)
args = parser.parse_args()

start = date(args.year, 3 * (args.quarter - 1) + 1, 1)
end = date(args.year + 1, 1, 1) if args.quarter == 4 else date(
    args.year, start.month + 3, 1
)

batch = f"Q{args.quarter}_{args.year}"
archive_folder = f"data_{batch}"
archive_path = Path("data") / f"{archive_folder}.zip"
output_path = Path("data") / f"ssd_drive_days_{batch}.csv"

# Keep the original output name for the existing Q4 pipeline.
if batch == "Q4_2022":
    output_path = Path("data/ssd_drive_days.csv")

expected_files = [
    f"{archive_folder}/{start + timedelta(days=offset)}.csv"
    for offset in range((end - start).days)
]
rows_written = 0

with ZipFile(archive_path) as archive:
    names = archive.namelist()
    missing = [name for name in expected_files if name not in names]
    repeated = [name for name in expected_files if names.count(name) > 1]
    if missing or repeated:
        raise SystemExit(f"Missing daily files: {missing}. Repeated files: {repeated}.")

    with TemporaryDirectory(dir=output_path.parent) as temp_dir:
        temp_path = Path(temp_dir) / output_path.name
        with temp_path.open("w", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=COLUMNS)
            writer.writeheader()

            for filename in expected_files:
                with archive.open(filename) as daily_file:
                    rows = csv.DictReader(TextIOWrapper(daily_file, encoding="utf-8-sig"))
                    if not set(COLUMNS).issubset(rows.fieldnames or []):
                        raise SystemExit(f"Missing required columns in {filename}.")

                    for row in rows:
                        if row["model"] in SSD_MODELS:
                            writer.writerow({column: row[column] for column in COLUMNS})
                            rows_written += 1

        if rows_written == 0:
            raise SystemExit(f"No matching SSD records found in {archive_path}.")

        temp_path.replace(output_path)

print(f"Daily files read: {len(expected_files)}")
print(f"SSD rows saved: {rows_written:,}")
print(f"Output: {output_path}")