import csv
from io import TextIOWrapper
from zipfile import ZipFile

ssd_models = {
    "DELLBOSS VD",
    "CT250MX500SSD1",
    "Seagate BarraCuda SSD ZA250CM10002",
    "Seagate BarraCuda 120 SSD ZA250CM10003",
}

columns = ["date", "serial_number", "model", "failure"]
output_path = "data/ssd_drive_days.csv"
rows_written = 0

with ZipFile("data/data_Q4_2022.zip") as archive:
    daily_files = sorted(
        name for name in archive.namelist()
        if name.startswith("data_Q4_2022/2022-") and name.endswith(".csv")
    )

    if len(daily_files) != 92:
        raise ValueError(f"Expected 92 daily files, found {len(daily_files)}")

    with open(output_path, "w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=columns)
        writer.writeheader()

        for file_name in daily_files:
            with archive.open(file_name) as daily_file:
                rows = csv.DictReader(TextIOWrapper(daily_file, encoding="utf-8-sig"))
                for row in rows:
                    if row["model"] in ssd_models:
                        writer.writerow({column: row[column] for column in columns})
                        rows_written += 1

print(f"Daily files read: {len(daily_files)}")
print(f"SSD rows saved: {rows_written:,}")
print(f"Output: {output_path}")