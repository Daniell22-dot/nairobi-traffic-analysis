import json
import tempfile
import unittest
from pathlib import Path

from nairobi_traffic.geojson import validate_geojson


class GeoJsonValidationTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / "layer.geojson"

    def tearDown(self):
        self.directory.cleanup()

    def write(self, data):
        with self.path.open("w", encoding="utf-8") as handle:
            json.dump(data, handle)

    def test_valid_layer(self):
        self.write(
            {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "geometry": {"type": "Point", "coordinates": [36.82, -1.28]},
                        "properties": {"speed": 12.5},
                    }
                ],
            }
        )
        result = validate_geojson(self.path, (36.8, -1.3, 36.9, -1.2))
        self.assertTrue(result["valid"])
        self.assertEqual(result["features"], 1)

    def test_rejects_nan_property(self):
        with self.path.open("w", encoding="utf-8") as handle:
            handle.write('{"type":"FeatureCollection","features":[{"type":"Feature","geometry":{"type":"Point","coordinates":[36.82,-1.28]},"properties":{"speed":NaN}}]}')
        result = validate_geojson(self.path)
        self.assertFalse(result["valid"])

    def test_accepts_buffer_for_osm_ways(self):
        self.write(
            {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "geometry": {"type": "Point", "coordinates": [36.79, -1.28]},
                        "properties": {},
                    }
                ],
            }
        )
        self.assertFalse(validate_geojson(self.path, (36.8, -1.3, 36.9, -1.2))["valid"])
        self.assertTrue(validate_geojson(self.path, (36.8, -1.3, 36.9, -1.2), 0.02)["valid"])

    def test_rejects_coordinate_outside_area(self):
        self.write(
            {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "geometry": {"type": "Point", "coordinates": [40.0, -1.28]},
                        "properties": {},
                    }
                ],
            }
        )
        result = validate_geojson(self.path, (36.8, -1.3, 36.9, -1.2))
        self.assertFalse(result["valid"])


if __name__ == "__main__":
    unittest.main()
