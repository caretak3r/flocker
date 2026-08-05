import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from flock_tools import db
from flock_tools.cli import cmd_track
from flock_tools.export.report import generate_report
from flock_tools.models import CameraSighting
from flock_tools.scanners.wigle import WiGLEScanner


class _Response:
    def __init__(self, payload):
        self.payload = payload

    def json(self):
        return self.payload


class WigleClassificationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_patch = patch.object(db, "DB_PATH", Path(self.temp_dir.name) / "flock.db")
        self.db_patch.start()
        db.init_db()

    def tearDown(self):
        self.db_patch.stop()
        self.temp_dir.cleanup()

    def _scanner(self):
        scanner = WiGLEScanner(api_name="fixture", api_token="fixture")
        scanner._request = Mock(return_value=_Response({
            "results": [{
                "ssid": "FLOCK-CONDOR-001",
                "netid": "00:11:22:33:44:55",
                "trilat": 40.0,
                "trilong": -75.0,
            }],
            "totalResults": 1,
        }))
        return scanner

    def test_search_and_bbox_paths_classify_results_before_persistence(self):
        scanner = self._scanner()

        self.assertEqual("condor", scanner.search_all_flock()[0].device_type)
        self.assertEqual("condor", scanner.search_bbox(39, -76, 41, -74)[0].device_type)

        scanner.scan_bbox_and_save(39, -76, 41, -74)
        self.assertEqual("condor", db.get_cameras(source="wigle")[0]["device_type"])
        self.assertEqual({"condor": 1}, db.get_stats(source="wigle")["by_type"])
        self.assertIn("condor", generate_report(source="wigle"))

        scanner.scan_and_save()
        self.assertEqual("condor", db.get_cameras(source="wigle")[0]["device_type"])

    def test_tracking_persists_preclassified_results(self):
        scanner = self._scanner()
        result = scanner.search_all_flock()[0]
        scanner.search_all_flock = Mock(return_value=[result])
        args = type("Args", (), {"interval": 24, "count": 1})()

        with patch("flock_tools.scanners.wigle.WiGLEScanner", return_value=scanner):
            cmd_track(args)

        self.assertEqual("condor", db.get_cameras(source="wigle")[0]["device_type"])

    def test_upsert_enriches_existing_camera_classification(self):
        sighting = CameraSighting(
            ssid="FLOCK-CONDOR-001",
            bssid="00:11:22:33:44:55",
            lat=40.0,
            lon=-75.0,
            source="wigle",
        )
        db.upsert_camera(sighting)
        sighting.device_type = "condor"
        db.upsert_camera(sighting)

        sighting.device_type = None
        db.upsert_camera(sighting)

        self.assertEqual("condor", db.get_cameras(source="wigle")[0]["device_type"])


if __name__ == "__main__":
    unittest.main()
