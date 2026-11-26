import unittest

from nairobi_traffic.analysis import congestion_class, point_to_segment_m, reference_speed
from nairobi_traffic.osm import haversine, tile_boxes


class GeometryAndClassificationTests(unittest.TestCase):
    def test_haversine_one_degree(self):
        self.assertAlmostEqual(haversine((0.0, 0.0), (1.0, 0.0)), 111195.0, delta=100.0)

    def test_point_on_segment(self):
        distance = point_to_segment_m((36.82, -1.28), (36.81, -1.28), (36.83, -1.28))
        self.assertLess(distance, 1.0)

    def test_tile_boxes(self):
        boxes = tile_boxes((36.78, -1.33, 36.82, -1.31), 0.02)
        self.assertEqual(len(boxes), 2)
        self.assertEqual(boxes[0], (36.78, -1.33, 36.8, -1.31))

    def test_reference_speed(self):
        self.assertEqual(reference_speed({"maxspeed": "50", "highway": "primary"}), (50.0, "osm_maxspeed"))
        self.assertEqual(reference_speed({"maxspeed": "", "highway": "primary"}), (50.0, "road_class_assumption"))

    def test_congestion_bands(self):
        self.assertEqual(congestion_class(0.9), "Free flow")
        self.assertEqual(congestion_class(0.5), "Heavy")


if __name__ == "__main__":
    unittest.main()
