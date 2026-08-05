import itertools
import unittest

from flock_tools.analyzers.clustering import dbscan_cluster


class DbscanTests(unittest.TestCase):
    def test_density_reachable_border_points_are_order_independent(self):
        points = [
            {"device_id": "west", "lat": 0.0, "lon": 0.0},
            {"device_id": "core", "lat": 0.0, "lon": 0.0005},
            {"device_id": "east", "lat": 0.0, "lon": 0.0010},
        ]

        for ordered_points in itertools.permutations(points):
            with self.subTest(order=[p["device_id"] for p in ordered_points]):
                clusters = dbscan_cluster(list(ordered_points), eps_m=60, min_pts=3)
                self.assertEqual(1, len(clusters))
                members = clusters[0]["members"]
                self.assertEqual(
                    {"west", "core", "east"},
                    {member["device_id"] for member in members},
                )

    def test_isolated_points_remain_unclustered(self):
        points = [
            {"device_id": "one", "lat": 0.0, "lon": 0.0},
            {"device_id": "two", "lat": 1.0, "lon": 1.0},
        ]

        self.assertEqual({}, dbscan_cluster(points, eps_m=60, min_pts=2))


if __name__ == "__main__":
    unittest.main()
