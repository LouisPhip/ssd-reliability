import os
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.request import urlopen

import psycopg


archive_base = "https://f001.backblazeb2.com/file/Backblaze-Hard-Drive-Data"

with psycopg.connect(os.environ["DATABASE_URL"]) as connection:
    latest = connection.execute(
        "SELECT MAX(quarter_start) FROM ingested_quarters"
    ).fetchone()[0]

if latest is None:
    raise SystemExit("Load an initial quarter before running automatic ingestion.")

if latest.month == 10:
    next_quarter = date(latest.year + 1, 1, 1)
else:
    next_quarter = date(latest.year, latest.month + 3, 1)

quarter = (next_quarter.month - 1) // 3 + 1
batch = f"Q{quarter}_{next_quarter.year}"
data_dir = Path("data")
data_dir.mkdir(exist_ok=True)

filename = f"data_{batch}.zip"
archive_path = data_dir / filename
csv_path = data_dir / f"ssd_drive_days_{batch}.csv"
quarter_args = ["--year", str(next_quarter.year), "--quarter", str(quarter)]

print(f"Latest completed quarter: {latest}", flush=True)
print(f"Checking and downloading {filename}", flush=True)

with TemporaryDirectory(dir=data_dir) as folder:
    partial_path = Path(folder) / filename
    try:
        response = urlopen(f"{archive_base}/{filename}", timeout=60)
    except HTTPError as error:
        if error.code == 404:
            print(f"{batch}: Archive unavailable. Nothing to load.")
            sys.exit(0)
        raise

    with response, partial_path.open("wb") as output:
        shutil.copyfileobj(response, output, length=1024 * 1024)
    partial_path.replace(archive_path)

print(f"Extracting {batch}", flush=True)
subprocess.run(
    [sys.executable, "src/extract_ssds.py", *quarter_args],
    check=True,
)

print(f"Validating and loading {batch}", flush=True)
subprocess.run(
    [sys.executable, "src/load_drive_days.py", *quarter_args, "--csv", str(csv_path)],
    check=True,
)