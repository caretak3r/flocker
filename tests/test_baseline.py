import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from flock_tools import db
from flock_tools.export.report import generate_report
from flock_tools.models import CameraSighting


class DatabaseBaselineTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "flock.db"
        self.db_patch = patch.object(db, "DB_PATH", self.db_path)
        self.db_patch.start()
        db.init_db()

    def tearDown(self):
        self.db_patch.stop()
        self.temp_dir.cleanup()

    def test_camera_round_trip_and_source_filtered_report(self):
        observed = datetime(2026, 1, 2, 3, 4, 5)
        db.upsert_camera(CameraSighting(
            ssid="FLOCK-CONDOR-001",
            bssid="00:11:22:33:44:55",
            lat=40.0,
            lon=-75.0,
            source="wigle",
            signal=-42,
            first_seen=observed,
            last_seen=observed,
            device_type="condor",
        ))
        db.upsert_camera(CameraSighting(
            ssid="OTHER-001",
            bssid="aa:bb:cc:dd:ee:ff",
            lat=41.0,
            lon=-74.0,
            source="other",
            signal=-10,
            first_seen=observed,
            last_seen=observed,
        ))

        cameras = db.get_cameras(source="wigle")
        self.assertEqual(["001"], [camera["device_id"] for camera in cameras])
        self.assertEqual("condor", cameras[0]["device_type"])

        report = generate_report(source="wigle")
        self.assertIn("FLOCK-CONDOR-001", report)
        self.assertNotIn("OTHER-001", report)


class CliBaselineTests(unittest.TestCase):
    def test_module_help_is_available(self):
        result = subprocess.run(
            [sys.executable, "-m", "flock_tools.cli", "--help"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("Scan WiGLE for Flock SSIDs", result.stdout)


if __name__ == "__main__":
    unittest.main()
