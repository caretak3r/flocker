import json
import tempfile
import unittest
from pathlib import Path

from flock_tools.analyzers.apk import scan_for_secrets
from flock_tools.cli import format_apk_report


class ApkSecretRedactionTests(unittest.TestCase):
    def test_scanner_and_formatted_report_do_not_expose_matched_value(self):
        fixture_secret = "fixture-super-secret-value-1234"
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "Config.java"
            source.write_text(f'api_key = "{fixture_secret}";', encoding="utf-8")

            findings = scan_for_secrets(Path(temp_dir))

        self.assertTrue(findings)
        serialized = json.dumps(findings)
        self.assertNotIn(fixture_secret, serialized)
        self.assertIn("fingerprint", findings[0])
        self.assertNotIn("match", findings[0])
        self.assertNotIn("context", findings[0])

        report = {
            "secrets_found": len(findings),
            "secrets": findings,
        }
        self.assertNotIn(fixture_secret, format_apk_report(report))


if __name__ == "__main__":
    unittest.main()
