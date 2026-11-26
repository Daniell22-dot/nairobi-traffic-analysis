import json
import tempfile
import unittest
from pathlib import Path

from nairobi_traffic.web import _compact_geometry, build_payload, write_payload


class WebPayloadTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        self.hourly = self.root / "hourly"
        self.hourly.mkdir()
        summary = {
            "generated_at_utc": "2026-01-01T00:00:00+00:00",
            "study_area": {"name": "test", "bbox_wgs84": [36.78, -1.33, 36.88, -1.24]},
            "data_sources": [],
            "assumptions": [],
            "limitations": [],
            "results": {
                "matched_trips": 10,
                "unmatched_trips": 2,
                "roads_with_observations": 1,
                "hourly_feature_counts": {"08": 1},
                "corridors": [],
            },
        }
        (self.root / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
        roads = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "geometry": {"type": "LineString", "coordinates": [[36.820001, -1.280001], [36.830001, -1.280001]]},
                    "properties": {
                        "id": "way/1",
                        "name": "Test Road",
                        "highway": "primary",
                        "median_speed_kmh": 20.0,
                        "congestion_index": 0.6,
                        "congestion_class": "Moderate",
                        "sample_count": 5,
                        "peak_hour": 8,
                    },
                }
            ],
        }
        (self.root / "roads.geojson").write_text(json.dumps(roads), encoding="utf-8")
        hourly = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "geometry": {"type": "LineString", "coordinates": [[36.82, -1.28], [36.83, -1.28]]},
                    "properties": {
                        "id": "way/1",
                        "hourly_median_speed_kmh": 18.0,
                        "hourly_congestion_index": 0.64,
                        "hourly_congestion_class": "Moderate",
                        "hourly_sample_count": 3,
                    },
                }
            ],
        }
        (self.hourly / "hourly_congestion_08.geojson").write_text(json.dumps(hourly), encoding="utf-8")

    def tearDown(self):
        self.directory.cleanup()

    def test_payload_structure(self):
        payload = build_payload(
            self.root / "summary.json", self.root / "roads.geojson", self.hourly
        )
        self.assertEqual(len(payload["roads"]), 1)
        self.assertEqual(payload["roads"][0]["coordinates"][0], [36.82, -1.28])
        self.assertEqual(payload["hourly"]["08"]["way/1"]["speed"], 18.0)
        self.assertEqual(payload["meta"]["matched_trips"], 10)
        target = write_payload(payload, self.root / "out" / "dashboard.json")
        self.assertTrue(target.exists())
        self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["roads"][0]["id"], "way/1")

    def test_point_geometry_compaction(self):
        geometry = _compact_geometry(
            {"geometry": {"type": "Point", "coordinates": [36.820001, -1.280001]}}
        )
        self.assertEqual(geometry, {"type": "Point", "coordinates": [36.82, -1.28]})


if __name__ == "__main__":
    unittest.main()
