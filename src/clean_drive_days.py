import csv

source = "data/ssd_drive_days.csv"
destination = "data/ssd_drive_days_clean.csv"
unique_rows = {}
duplicates_removed = 0

with open(source, newline="", encoding="utf-8") as input_file:
    reader = csv.DictReader(input_file)
    columns = reader.fieldnames

    for row in reader:
        key = (row["date"], row["model"], row["serial_number"])
        previous = unique_rows.get(key)

        if previous is None:
            unique_rows[key] = row
        elif row == previous:
            duplicates_removed += 1
        else:
            raise SystemExit(f"FAIL: Conflicting drive-day on line {reader.line_num}.")

with open(destination, "w", newline="", encoding="utf-8") as output_file:
    writer = csv.DictWriter(output_file, fieldnames=columns)
    writer.writeheader()
    writer.writerows(unique_rows.values())

print(f"Duplicates removed: {duplicates_removed:,}")
print(f"Drive-days saved: {len(unique_rows):,}")