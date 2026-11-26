import tempfile
import unittest
from pathlib import Path

from nairobi_traffic.planning import (
    build_alternatives,
    build_brt_corridors,
    dijkstra,
    load_network,
    load_transit,
)

OSM_XML = """<?xml version="1.0" encoding="UTF-8"?>
<osm version="0.6">
  <node id="1" lat="-1.2800" lon="36.8200"/>
  <node id="2" lat="-1.2800" lon="36.8300"/>
  <node id="3" lat="-1.2790" lon="36.8350"/>
  <node id="4" lat="-1.2800" lon="36.8400"/>
  <node id="99" lat="-1.2795" lon="36.8250">
    <tag k="highway" v="bus_stop"/>
    <tag k="name" v="Test Stop"/>
  </node>
  <way id="10">
    <nd ref="1"/><nd ref="2"/><nd ref="4"/>
    <tag k="highway" v="primary"/>
    <tag k="name" v="Test Road"/>
  </way>
  <way id="11">
    <nd ref="1"/><nd ref="3"/><nd ref="4"/>
    <tag k="highway" v="secondary"/>
    <tag k="name" v="Detour Road"/>
  </way>
</osm>
"""


class PlanningTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / "tile.xml"
        self.path.write_text(OSM_XML, encoding="utf-8")
        self.nodes, self.ways = load_network([self.path])
        self.stops = load_transit([self.path])

    def tearDown(self):
        self.directory.cleanup()

    def test_loads_real_network_and_transit_features(self):
        self.assertEqual(len(self.nodes), 5)
        self.assertEqual(set(self.ways), {"10", "11"})
        self.assertEqual(len(self.stops), 1)
        self.assertEqual(self.stops[0]["name"], "Test Stop")

    def test_dijkstra_can_exclude_a_way(self):
        from nairobi_traffic.planning import build_adjacency

        observed = [
            {"osm_id": 10, "median_speed_kmh": 20.0, "sample_count": 100},
            {"osm_id": 11, "median_speed_kmh": 40.0, "sample_count": 100},
        ]
        adjacency = build_adjacency(self.nodes, self.ways, observed)
        path, seconds = dijkstra(adjacency, "1", "4", excluded_way="10")
        self.assertEqual(path[0], "1")
        self.assertEqual(path[-1], "4")
        self.assertIn("3", path)
        self.assertGreater(seconds, 0)

    def test_alternative_route_uses_observed_speed(self):
        observed = [
            {
                "osm_id": 10,
                "name": "Test Road",
                "median_speed_kmh": 20.0,
                "sample_count": 100,
                "congestion_index": 0.6,
                "length_m": 2200.0,
            }
        ]
        collection = build_alternatives(self.nodes, self.ways, observed)
        self.assertEqual(len(collection["features"]), 1)
        properties = collection["features"][0]["properties"]
        self.assertEqual(properties["blocked_way_id"], 10)
        self.assertGreater(properties["time_saved_min"], 0)

    def test_brt_corridors_include_bus_stop_coverage(self):
        road = {
            "geometry": {"type": "LineString", "coordinates": [[36.82, -1.28], [36.84, -1.28]]},
            "properties": {
                "id": "way/10",
                "name": "Test Road",
                "length_m": 2200.0,
                "sample_count": 200,
                "median_speed_kmh": 20.0,
                "congestion_index": 0.6,
            },
        }
        second = {
            "geometry": {"type": "LineString", "coordinates": [[36.84, -1.28], [36.85, -1.28]]},
            "properties": {
                "id": "way/12",
                "name": "Test Road",
                "length_m": 1100.0,
                "sample_count": 100,
                "median_speed_kmh": 18.0,
                "congestion_index": 0.7,
            },
        }
        collection = build_brt_corridors([road, second], self.stops)
        self.assertEqual(len(collection["features"]), 1)
        item = collection["features"][0]
        self.assertEqual(item["geometry"]["type"], "MultiLineString")
        self.assertEqual(item["properties"]["bus_stops_within_300m"], 1)
        self.assertEqual(item["properties"]["priority_rank"], 1)


if __name__ == "__main__":
    unittest.main()
