import unittest
from unittest.mock import Mock, patch

from flock_tools.cli import cmd_scan_shodan
from flock_tools.models import ShodanResult
from flock_tools.scanners.shodan import FLOCK_QUERIES, ShodanScanner


class ShodanScannerTests(unittest.TestCase):
    def test_all_flock_queries_apply_constraints_and_deduplicate_hosts(self):
        scanner = ShodanScanner.__new__(ShodanScanner)
        duplicate = ShodanResult(ip="192.0.2.1", port=8443, transport="tcp", lat=0, lon=0)
        scanner.search = Mock(return_value=[duplicate])

        results = scanner.search_all_queries(port=8443, country="US")

        self.assertEqual([duplicate], results)
        queries = [call.kwargs["query"] for call in scanner.search.call_args_list]
        self.assertEqual(len(FLOCK_QUERIES), len(queries))
        for query in queries:
            self.assertIn("port:8443", query)
            self.assertNotIn("port:8080", query)
            self.assertIn("country:US", query)

    @patch("flock_tools.db.finish_scan")
    @patch("flock_tools.db.start_scan", return_value=7)
    @patch("flock_tools.db.init_db")
    @patch("flock_tools.db.upsert_shodan")
    @patch("flock_tools.scanners.shodan.ShodanScanner")
    def test_cli_uses_flock_query_dispatcher(
        self, scanner_class, upsert, _init_db, _start_scan, finish_scan
    ):
        result = ShodanResult(ip="192.0.2.1", port=8443, transport="tcp", lat=0, lon=0)
        scanner = scanner_class.return_value
        scanner.search_all_queries.return_value = [result]
        args = type("Args", (), {"port": 8443, "country": "US"})()

        cmd_scan_shodan(args)

        scanner.search_all_queries.assert_called_once_with(port=8443, country="US")
        upsert.assert_called_once_with(result)
        finish_scan.assert_called_once_with(7, 1)


if __name__ == "__main__":
    unittest.main()
