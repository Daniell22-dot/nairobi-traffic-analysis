import tempfile
import unittest
from pathlib import Path

from nairobi_traffic.config import TRIP_FIELDS
from nairobi_traffic.trips import grid_aggregates, load_trips

BBOX = (36.78, -1.33, 36.88, -1.24)


class TripIngestTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / "trips.csv"

    def tearDown(self):
        self.directory.cleanup()

    def write_rows(self, rows):
        with self.path.open("w", encoding="utf-8", newline="") as handle:
            writer = __import__("csv").DictWriter(handle, TRIP_FIELDS)
            writer.writeheader()
            for row in rows:
                base = {field: "" for field in TRIP_FIELDS}
                base.update(row)
                writer.writerow(base)

    def test_filters_invalid_and_distant_rows(self):
        self.write_rows(
            [
                {
                    "user_id": "a",
                    "start_date": "2023-11-13",
                    "start_time": "08:10:00",
                    "start_lat": "-1.2800",
                    "start_lon": "36.8200",
                    "avg_speed_kmh": "20",
                    "avg_moving_speed_kmh": "22",
                    "max_speed_kmh": "40",
                },
                {
                    "user_id": "b",
                    "start_date": "2023-11-13",
                    "start_time": "09:10:00",
                    "start_lat": "-0.9000",
                    "start_lon": "37.2000",
                    "avg_speed_kmh": "20",
                    "avg_moving_speed_kmh": "22",
                    "max_speed_kmh": "40",
                },
                {
                    "user_id": "c",
                    "start_date": "2023-11-13",
                    "start_time": "10:10:00",
                    "start_lat": "-1.2800",
                    "start_lon": "36.8200",
                    "avg_speed_kmh": "500",
                    "avg_moving_speed_kmh": "22",
                    "max_speed_kmh": "40",
                },
            ]
        )
        trips, rejected = load_trips([self.path], BBOX)
        self.assertEqual(len(trips), 1)
        self.assertEqual(trips[0]["hour"], 8)
        self.assertEqual(rejected["outside_study_area"], 1)
        self.assertEqual(rejected["speed_out_of_range"], 1)
        cells = grid_aggregates(trips)
        self.assertEqual(cells[0]["sample_count"], 1)
        self.assertEqual(cells[0]["hour"], 8)


if __name__ == "__main__":
    unittest.main()
