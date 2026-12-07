import argparse
import csv
import os
import subprocess
import sys
from datetime import date
from getpass import getpass

import psycopg


parser = argparse.ArgumentParser(description="Load validated SSD drive-days into Postgres.")
parser.add_argument("--csv", default="data/ssd_drive_days_clean.csv")
parser.add_argument("--year", type=int, default=2022)
parser.add_argument("--quarter", type=int, choices=[1, 2, 3, 4], default=4)
args = parser.parse_args()

start = date(args.year, 3 * (args.quarter - 1) + 1, 1)
if args.quarter == 4:
    end = date(args.year + 1, 1, 1)
else:
    end = date(args.year, start.month + 3, 1)

subprocess.run(
    [
        sys.executable, "src/validate_drive_days.py",
        "--csv", args.csv,
        "--year", str(args.year),
        "--quarter", str(args.quarter),
    ],
    check=True,
)

with open(args.csv, newline="", encoding="utf-8") as file:
    header = next(csv.reader(file))
    if header != ["date", "serial_number", "model", "failure"]:
        raise SystemExit("FAIL: CSV columns must match the loader's column order.")

database_url = os.environ.get("DATABASE_URL") or getpass("Paste Neon connection URL: ")

with psycopg.connect(database_url) as connection:
    with connection.cursor() as cursor:
        cursor.execute("""
            CREATE TEMP TABLE staged_drive_days
            (LIKE ssd_drive_days INCLUDING ALL)
            ON COMMIT DROP
        """)

        with open(args.csv, "rb") as file:
            with cursor.copy("""
                COPY staged_drive_days (date, serial_number, model, failure)
                FROM STDIN WITH (FORMAT CSV, HEADER TRUE)
            """) as copy:
                while chunk := file.read(1024 * 1024):
                    copy.write(chunk)

        cursor.execute("""
            INSERT INTO ssd_drive_days (date, serial_number, model, failure)
            SELECT date, serial_number, model, failure
            FROM staged_drive_days
            ON CONFLICT (date, model, serial_number) DO NOTHING
        """)
        inserted = cursor.rowcount

        cursor.execute("""
            SELECT COUNT(*), COUNT(*) FILTER (WHERE s.failure = d.failure)
            FROM staged_drive_days AS s
            LEFT JOIN ssd_drive_days AS d USING (date, model, serial_number)
        """)
        staged, matching = cursor.fetchone()

        cursor.execute("""
            SELECT COUNT(*) FROM ssd_drive_days
            WHERE date >= %s AND date < %s
        """, (start, end))
        quarter_total = cursor.fetchone()[0]

        if not staged or staged != matching or staged != quarter_total:
            raise SystemExit("FAIL: Stored quarter differs from the input. Load rolled back.")

        cursor.execute("""
            INSERT INTO ingested_quarters (quarter_start, drive_days)
            VALUES (%s, %s)
            ON CONFLICT (quarter_start) DO UPDATE
            SET drive_days = EXCLUDED.drive_days
            WHERE ingested_quarters.drive_days IS DISTINCT FROM EXCLUDED.drive_days
        """, (start, quarter_total))

print(f"Rows inserted: {inserted:,}")
print(f"Drive-days in Neon for quarter starting {start}: {quarter_total:,}")