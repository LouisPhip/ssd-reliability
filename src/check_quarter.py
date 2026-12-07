import argparse
import os
from datetime import date
from getpass import getpass

import psycopg

parser = argparse.ArgumentParser()
parser.add_argument("quarter_start", type=date.fromisoformat)
args = parser.parse_args()

database_url = os.environ.get("DATABASE_URL") or getpass("Paste Neon connection URL: ")

with psycopg.connect(database_url) as connection:
    result = connection.execute(
        "SELECT drive_days FROM ingested_quarters WHERE quarter_start = %s",
        (args.quarter_start,),
    ).fetchone()

if result is None:
    print(f"{args.quarter_start}: No completed load recorded.")
else:
    print(f"{args.quarter_start}: Already loaded ({result[0]:,} drive-days). Skip.")