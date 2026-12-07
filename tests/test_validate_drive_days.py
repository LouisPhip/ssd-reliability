import csv
import subprocess
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory


VALIDATOR = Path(__file__).resolve().parents[1] / "src" / "validate_drive_days.py"


class TestDriveDayValidation(unittest.TestCase):
    def run_validator(self, missing_dates):
        with TemporaryDirectory() as folder:
            data_dir = Path(folder) / "data"
            data_dir.mkdir()

            with (data_dir / "ssd_drive_days_clean.csv").open(
                "w", newline="", encoding="utf-8"
            ) as file:
                writer = csv.writer(file)
                writer.writerow(["date", "serial_number", "model", "failure"])

                for offset in range(92):
                    day = (date(2022, 10, 1) + timedelta(days=offset)).isoformat()
                    if day not in missing_dates:
                        writer.writerow([day, "test-drive", "DELLBOSS VD", 0])

            return subprocess.run(
                [sys.executable, str(VALIDATOR)],
                cwd=folder,
                capture_output=True,
                text=True,
            )

    def test_known_gap_passes_with_warning(self):
        result = self.run_validator({"2022-12-10"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("WARN: Known source gap: 2022-12-10", result.stdout)

    def test_additional_missing_date_fails(self):
        result = self.run_validator({"2022-12-09", "2022-12-10"})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unexplained missing dates: ['2022-12-09']", result.stderr)