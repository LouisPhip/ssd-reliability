import os
from datetime import date
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import psycopg

archive_base = "https://f001.backblazeb2.com/file/Backblaze-Hard-Drive-Data"
quarters = {
    date(2022, 10, 1): "data_Q4_2022.zip",
    date(2023, 1, 1): "data_Q1_2023.zip",
}

with psycopg.connect(os.environ["DATABASE_URL"]) as connection:
    loaded = dict(connection.execute(
        "SELECT quarter_start, drive_days FROM ingested_quarters"
    ).fetchall())

for quarter_start, filename in quarters.items():
    if quarter_start in loaded:
        days = loaded[quarter_start]
        print(f"{quarter_start}: Already loaded ({days:,} drive-days). Skip.")
        continue

    request = Request(f"{archive_base}/{filename}", method="HEAD")
    try:
        with urlopen(request, timeout=30):
            print(f"{quarter_start}: Published and ready for ingestion.")
    except HTTPError as error:
        if error.code == 404:
            print(f"{quarter_start}: Archive not available at the configured URL.")
        else:
            raise SystemExit(f"{quarter_start}: Archive check failed (HTTP {error.code}).")
    except URLError as error:
        raise SystemExit(f"{quarter_start}: Archive check failed: {error.reason}")