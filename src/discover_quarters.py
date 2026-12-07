import os
import re
from datetime import date
from urllib.request import urlopen

import psycopg

catalog_url = "https://www.backblaze.com/cloud-storage/resources/hard-drive-test-data"

with urlopen(catalog_url, timeout=30) as response:
    page = response.read().decode("utf-8")

matches = re.findall(r'/data_Q([1-4])_(20\d{2})\.zip\b', page)
published = {
    date(int(year), 3 * (int(quarter) - 1) + 1, 1)
    for quarter, year in matches
}
if date(2022, 10, 1) not in published:
    raise SystemExit("Expected Q4 2022 archive link was not found in the catalog.")

with psycopg.connect(os.environ["DATABASE_URL"]) as connection:
    loaded = dict(connection.execute(
        "SELECT quarter_start, drive_days FROM ingested_quarters"
    ).fetchall())

print(f"Published quarters found: {len(published)}")
for quarter_start in sorted(published):
    if quarter_start in loaded:
        print(f"{quarter_start}: Already loaded ({loaded[quarter_start]:,} drive-days). Skip.")
    else:
        print(f"{quarter_start}: Published and not yet loaded.")