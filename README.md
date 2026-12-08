# Backblaze SSD reliability pipeline

Can a scheduled data pipeline turn Backblaze drive logs into a reliable quarterly dataset without counting the same drive-day twice?

## Short answer

Yes. This Python and PostgreSQL pipeline has verified 945,292 drive-days across four SSD models and four quarters. In a manually triggered GitHub Actions run, it found the next quarter, downloaded the archive, validated all 92 dates, and inserted 245,378 new drive-days into Neon.

[See the successful Q3 2023 run](https://github.com/LouisPhip/ssd-reliability/actions/runs/47935469426)

## Results in detail

| Quarter | Verified drive-days | What the run demonstrated |
|---|---:|---| 
| Q4 2022 | 228,757 | Removed 2,556 duplicate records, documented one missing source date, and verified a rerun added zero rows |
| Q1 2023 | 233,636 | Validated all 90 dates and verified a rerun added zero rows |
| Q2 2023 | 237,521 | GitHub Actions validated all 91 dates and verified that the existing rows matched the batch |
| Q3 2023 | 245,378 | GitHub Actions downloaded, validated, and inserted the full batch |
| **Total** | **945,292** | |

The `ssd_quarterly_reliability` view reports unique drives, observed drive-days, failures, and failures per 1,000 drive-days for each model and quarter.

## Data

[Backblaze Drive Stats](https://www.backblaze.com/cloud-storage/resources/hard-drive-test-data) publishes quarterly ZIP archives of daily drive records. This project follows four boot SSD models and keeps the date, serial number, model, and failure flag. One drive-day is one observed date for a drive identified by its model and serial number.

## Method

1. Read the latest completed quarter from the `ingested_quarters` table in Neon.
2. Download the next quarter’s ZIP and extract records for the four models.
3. Validate date coverage, required values, unique drive-days, and failure flags.
4. Bulk-copy into a PostgreSQL staging table. Insert new keys and verify the stored quarter matches the input.
5. Record the completed quarter in the same transaction as the load. The next run uses that record to advance.

### What was removed

For the four models and fields used here, the file named December 10, 2022 contained the same 2,556 records as the December 11 file. Both files labeled those records December 11. The cleaning step kept one copy of each record. Validation reports December 10 as a known source gap and rejects any additional missing dates.

## Limitations

- The four models reflect Backblaze’s boot-drive fleet and workload. Low failure counts limit how confidently we can rank models.
- The workflow advances from the latest completed quarter, one quarter per run. Earlier gaps need a separate backfill.
- The weekly schedule is configured for Mondays at 14:23 UTC. The Q3 load above was verified using a manual trigger.

## Reproduce

Run the validation tests from the repository root:

```bash
python -m unittest discover -s tests -v
```

For a fresh PostgreSQL database, apply `sql/schema.sql`, `sql/ingestion_runs.sql`, and `sql/quarterly_reliability.sql` in that order. Install `psycopg[binary]==3.3.9` and configure `DATABASE_URL` for the loader.

To reproduce the Q4 2022 starting batch, place `data_Q4_2022.zip` in `data/`, then run:

```bash
python src/extract_ssds.py
python src/clean_drive_days.py
python src/load_drive_days.py
```

After the first successful load, set the `DATABASE_URL` repository secret and run **Check loaded quarter** from the GitHub Actions tab. The workflow uses the same command on its weekly schedule. Keep the connection string out of version control.

## Repository layout

| Path | Contents |
|---|---|
| `src/` | Extraction, cleaning, validation, loading, and quarter selection |
| `sql/` | PostgreSQL schema, ingestion log, and quarterly reliability view |
| `tests/` | Validation tests using generated CSVs |
| `.github/workflows/` | Validation on push and scheduled ingestion |