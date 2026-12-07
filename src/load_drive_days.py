import os
import subprocess
import sys
from getpass import getpass

import psycopg


csv_path = "data/ssd_drive_days_clean.csv"
subprocess.run([sys.executable, "src/validate_drive_days.py"], check=True)

database_url = os.environ.get("DATABASE_URL") or getpass("Paste Neon connection URL: ")

with psycopg.connect(database_url) as connection:
    with connection.cursor() as cursor:
        cursor.execute("""
            CREATE TEMP TABLE staged_drive_days
            (LIKE ssd_drive_days INCLUDING ALL)
            ON COMMIT DROP
        """)

        with open(csv_path, "rb") as file:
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

        cursor.execute("SELECT COUNT(*) FROM ssd_drive_days")
        total = cursor.fetchone()[0]

print(f"Rows inserted: {inserted:,}")
print(f"Total drive-days in Neon: {total:,}")