import math
import re
import statistics
from collections import defaultdict

from .config import (
    CONGESTION_BANDS,
    DATA_PROCESSED,
    DEFAULT_REFERENCE_SPEED,
    HOURLY_DIR,
    MATCH_RADIUS_M,
)
from .geojson import feature, feature_collection, write_geojson

INDEX_CELL = 0.01


def _project(point, origin):
    lon, lat = point
    origin_lon, origin_lat = origin
    scale = 111320.0 * math.cos(math.radians(origin_lat))
    return ((lon - origin_lon) * scale, (lat - origin_lat) * 110540.0)


def point_to_segment_m(point, start, end):
    origin = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
    px, py = _project(point, origin)
    ax, ay = _project(start, origin)
    bx, by = _project(end, origin)
    dx, dy = bx - ax, by - ay
    length_squared = dx * dx + dy * dy
    if length_squared == 0:
        return math.hypot(px - ax, py - ay)
    ratio = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length_squared))
    return math.hypot(px - (ax + ratio * dx), py - (ay + ratio * dy))


class SpatialIndex:
    def __init__(self, ways, cell=INDEX_CELL):
        self.cell = cell
        self.buckets = defaultdict(set)
        for way_id, way in ways.items():
            coordinates = way["coordinates"]
            lons = [point[0] for point in coordinates]
            lats = [point[1] for point in coordinates]
            ix0, ix1 = int(min(lons) / cell), int(max(lons) / cell)
            iy0, iy1 = int(min(lats) / cell), int(max(lats) / cell)
            for ix in range(ix0, ix1 + 1):
                for iy in range(iy0, iy1 + 1):
                    self.buckets[(ix, iy)].add(way_id)

    def candidates(self, point):
        ix, iy = int(point[0] / self.cell), int(point[1] / self.cell)
        found = set()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                found.update(self.buckets.get((ix + dx, iy + dy), ()))
        return found


def nearest_road(point, index, ways, radius=MATCH_RADIUS_M):
    best_id, best_distance = None, float("inf")
    for way_id in index.candidates(point):
        coordinates = ways[way_id]["coordinates"]
        for start, end in zip(coordinates, coordinates[1:]):
            distance = point_to_segment_m(point, start, end)
            if distance < best_distance:
                best_id, best_distance = way_id, distance
    if best_id is None or best_distance > radius:
        return None, best_distance
    return best_id, best_distance


def reference_speed(way):
    value = str(way.get("maxspeed", "")).strip().lower()
    match = re.search(r"(\d+(?:\.\d+)?)", value)
    if match:
        speed = float(match.group(1))
        if "mph" in value:
            speed *= 1.609344
        if 5.0 <= speed <= 150.0:
            return round(speed, 1), "osm_maxspeed"
    return DEFAULT_REFERENCE_SPEED.get(way["highway"], 40.0), "road_class_assumption"


def congestion_class(ratio):
    for threshold, label in CONGESTION_BANDS:
        if ratio >= threshold:
            return label
    return CONGESTION_BANDS[-1][1]


def aggregate(ways, trips, radius=MATCH_RADIUS_M):
    index = SpatialIndex(ways)
    buckets = defaultdict(list)
    matched, unmatched = 0, 0
    for trip in trips:
        way_id, distance = nearest_road((trip["longitude"], trip["latitude"]), index, ways, radius)
        if way_id is None:
            unmatched += 1
            continue
        buckets[(way_id, trip["hour"])].append(trip["speed_kmh"])
        matched += 1
    rows = []
    for way_id, way in ways.items():
        hourly = {hour: values for (matched_id, hour), values in buckets.items() if matched_id == way_id}
        if not hourly:
            continue
        overall = [value for values in hourly.values() for value in values]
        median_speed = statistics.median(overall)
        speed_limit, limit_source = reference_speed(way)
        ratio = min(median_speed / speed_limit, 1.5)
        index_value = round(max(0.0, 1.0 - ratio), 4)
        peak_hour = min(hourly, key=lambda hour: statistics.median(hourly[hour]))
        properties = {
            "id": f"way/{way_id}",
            "osm_id": way_id,
            "name": way["name"],
            "highway": way["highway"],
            "length_m": way["length_m"],
            "reference_speed_kmh": speed_limit,
            "reference_speed_source": limit_source,
            "sample_count": len(overall),
            "median_speed_kmh": round(median_speed, 2),
            "congestion_index": index_value,
            "congestion_class": congestion_class(ratio),
            "peak_hour": peak_hour,
            "hourly_median_speeds": {str(hour): round(statistics.median(values), 2) for hour, values in sorted(hourly.items())},
            "hourly_sample_counts": {str(hour): len(values) for hour, values in sorted(hourly.items())},
        }
        rows.append({"properties": properties, "geometry": way["coordinates"]})
    return rows, {"matched_trips": matched, "unmatched_trips": unmatched}


def roads_geojson(rows):
    features = []
    for row in rows:
        properties = dict(row["properties"])
        properties["hourly_median_speeds"] = str(properties["hourly_median_speeds"])
        properties["hourly_sample_counts"] = str(properties["hourly_sample_counts"])
        features.append(feature("LineString", row["geometry"], properties))
    return feature_collection(features)


def hourly_geojson(rows, hour):
    features = []
    for row in rows:
        counts = row["properties"]["hourly_sample_counts"]
        speeds = row["properties"]["hourly_median_speeds"]
        key = str(hour)
        if key not in counts:
            continue
        properties = {key2: value for key2, value in row["properties"].items() if not key2.startswith("hourly_")}
        properties["hour"] = hour
        properties["hourly_sample_count"] = counts[key]
        properties["hourly_median_speed_kmh"] = speeds[key]
        properties["hourly_congestion_index"] = round(
            max(0.0, 1.0 - speeds[key] / properties["reference_speed_kmh"]), 4
        )
        properties["hourly_congestion_class"] = congestion_class(
            speeds[key] / properties["reference_speed_kmh"]
        )
        features.append(feature("LineString", row["geometry"], properties))
    return feature_collection(features)


def corridor_summary(rows):
    grouped = defaultdict(list)
    for row in rows:
        name = row["properties"]["name"].strip()
        if name:
            grouped[name].append(row["properties"])
    result = []
    for name, items in grouped.items():
        samples = sum(item["sample_count"] for item in items)
        result.append(
            {
                "name": name,
                "segments": len(items),
                "sample_count": samples,
                "median_speed_kmh": round(statistics.median(item["median_speed_kmh"] for item in items), 2),
                "mean_congestion_index": round(
                    sum(item["congestion_index"] for item in items) / len(items), 4
                ),
            }
        )
    return sorted(result, key=lambda item: (-item["sample_count"], item["name"]))


def write_analysis(ways, trips):
    rows, match_report = aggregate(ways, trips)
    write_geojson(roads_geojson(rows), DATA_PROCESSED / "roads_with_observed_speed.geojson")
    HOURLY_DIR.mkdir(parents=True, exist_ok=True)
    hourly_counts = {}
    for hour in range(24):
        target = HOURLY_DIR / f"hourly_congestion_{hour:02d}.geojson"
        collection = hourly_geojson(rows, hour)
        write_geojson(collection, target)
        hourly_counts[f"{hour:02d}"] = len(collection["features"])
    report = {
        "matched_trips": match_report["matched_trips"],
        "unmatched_trips": match_report["unmatched_trips"],
        "roads_with_observations": len(rows),
        "hourly_feature_counts": hourly_counts,
        "corridors": corridor_summary(rows)[:15],
    }
    return report
