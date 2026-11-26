import heapq
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET

from .analysis import SpatialIndex, point_to_segment_m, reference_speed
from .config import DATA_PROCESSED, MAJOR_HIGHWAYS, OSM_TILES, OUTPUTS
from .geojson import feature, feature_collection, write_geojson
from .osm import haversine

TRANSIT_TAGS = {
    "highway": {"bus_stop"},
    "public_transport": {"platform", "station"},
    "amenity": {"bus_station"},
}
STOP_RADIUS_M = 300.0
MIN_CORRIDOR_SAMPLES = 100
MIN_ROUTE_SAMPLES = 20
MAX_CANDIDATE_ROUTES = 10


def _tags(element):
    return {tag.attrib["k"]: tag.attrib["v"] for tag in element.findall("tag")}


def _is_transit(tags):
    return any(tags.get(key) in values for key, values in TRANSIT_TAGS.items())


def load_network(paths):
    nodes = {}
    ways = {}
    for path in paths:
        root = ET.parse(path).getroot()
        for node in root.findall("node"):
            try:
                nodes[node.attrib["id"]] = (float(node.attrib["lon"]), float(node.attrib["lat"]))
            except (KeyError, ValueError):
                continue
        for way in root.findall("way"):
            tags = _tags(way)
            if tags.get("highway") not in MAJOR_HIGHWAYS:
                continue
            way_id = way.attrib["id"]
            if way_id in ways:
                continue
            node_ids = [nd.attrib.get("ref") for nd in way.findall("nd")]
            if len(node_ids) < 2 or any(node_id not in nodes for node_id in node_ids):
                continue
            ways[way_id] = {
                "node_ids": node_ids,
                "highway": tags["highway"],
                "name": tags.get("name", ""),
                "maxspeed": tags.get("maxspeed", ""),
            }
    return nodes, ways


def load_transit(paths):
    found = {}
    for path in paths:
        root = ET.parse(path).getroot()
        nodes = {}
        for node in root.findall("node"):
            try:
                nodes[node.attrib["id"]] = (float(node.attrib["lon"]), float(node.attrib["lat"]))
            except (KeyError, ValueError):
                continue
        for element in list(root.findall("node")) + list(root.findall("way")):
            tags = _tags(element)
            if not _is_transit(tags):
                continue
            element_id = element.attrib["id"]
            key = f"{element.tag}/{element_id}"
            if key in found:
                continue
            if element.tag == "node":
                point = nodes.get(element_id)
            else:
                points = [nodes[nd.attrib["ref"]] for nd in element.findall("nd") if nd.attrib.get("ref") in nodes]
                if not points:
                    continue
                point = (
                    sum(item[0] for item in points) / len(points),
                    sum(item[1] for item in points) / len(points),
                )
            if point is None:
                continue
            found[key] = {
                "id": key,
                "osm_type": element.tag,
                "osm_id": int(element_id),
                "name": tags.get("name", ""),
                "highway": tags.get("highway", ""),
                "public_transport": tags.get("public_transport", ""),
                "amenity": tags.get("amenity", ""),
                "coordinates": point,
            }
    return sorted(found.values(), key=lambda item: item["id"])


def transit_geojson(stops):
    features = []
    for stop in stops:
        properties = {key: value for key, value in stop.items() if key != "coordinates"}
        features.append(feature("Point", stop["coordinates"], properties))
    return feature_collection(features)


def read_geojson(path):
    with Path(path).open(encoding="utf-8") as handle:
        return json.load(handle)


def _stop_corridor_counts(stops, road_features):
    ways = {}
    corridor_by_id = {}
    for item in road_features:
        way_id = item["properties"]["id"]
        ways[way_id] = {"coordinates": item["geometry"]["coordinates"]}
        corridor_by_id[way_id] = item["properties"]["name"].strip()
    index = SpatialIndex(ways)
    counts = Counter()
    for stop in stops:
        point = stop["coordinates"]
        matched = set()
        for way_id in index.candidates(point):
            for start, end in zip(ways[way_id]["coordinates"], ways[way_id]["coordinates"][1:]):
                if point_to_segment_m(point, start, end) <= STOP_RADIUS_M:
                    matched.add(corridor_by_id[way_id])
                    break
        for name in matched:
            if name:
                counts[name] += 1
    return counts


def build_brt_corridors(road_features, stops, limit=15):
    grouped = defaultdict(list)
    for item in road_features:
        properties = item["properties"]
        name = properties["name"].strip()
        if not name:
            continue
        grouped[name].append(item)
    candidates = []
    for name, items in grouped.items():
        samples = sum(item["properties"]["sample_count"] for item in items)
        if len(items) < 2 or samples < MIN_CORRIDOR_SAMPLES:
            continue
        candidates.append(
            {
                "name": name,
                "segments": items,
                "samples": samples,
                "length_km": round(sum(item["properties"]["length_m"] for item in items) / 1000, 2),
                "median_speed": round(statistics.median(item["properties"]["median_speed_kmh"] for item in items), 2),
                "mean_index": round(
                    sum(item["properties"]["congestion_index"] for item in items) / len(items), 4
                ),
            }
        )
    candidates.sort(key=lambda item: (-item["mean_index"], -item["samples"], item["name"]))
    stop_counts = _stop_corridor_counts(stops, road_features)
    features = []
    for rank, candidate in enumerate(candidates[:limit], start=1):
        properties = {
            "id": f"brt-corridor/{rank:02d}",
            "name": candidate["name"],
            "priority_rank": rank,
            "segments": len(candidate["segments"]),
            "length_km": candidate["length_km"],
            "sample_count": candidate["samples"],
            "median_speed_kmh": candidate["median_speed"],
            "mean_congestion_index": candidate["mean_index"],
            "bus_stops_within_300m": stop_counts.get(candidate["name"], 0),
            "selection_basis": "ranked by mean congestion index on named roads with at least 100 probe samples",
        }
        lines = [item["geometry"]["coordinates"] for item in candidate["segments"]]
        features.append(feature("MultiLineString", lines, properties))
    return feature_collection(features)


def build_adjacency(nodes, ways, observed):
    speeds = {}
    for properties in observed:
        speeds[str(properties["osm_id"])] = properties["median_speed_kmh"]
    adjacency = defaultdict(list)
    for way_id, way in ways.items():
        speed = speeds.get(way_id)
        if not speed:
            speed, _ = reference_speed(way)
        seconds_per_metre = 3.6 / max(speed, 1.0)
        points = [nodes[node_id] for node_id in way["node_ids"]]
        for start_id, end_id, start, end in zip(
            way["node_ids"], way["node_ids"][1:], points, points[1:]
        ):
            metres = haversine(start, end)
            seconds = metres * seconds_per_metre
            adjacency[start_id].append((end_id, seconds, metres, way_id))
            adjacency[end_id].append((start_id, seconds, metres, way_id))
    return dict(adjacency)


def dijkstra(adjacency, start, end, excluded_way=None):
    if start not in adjacency or end not in adjacency:
        return None
    distances = {start: 0.0}
    previous = {}
    queue = [(0.0, start)]
    while queue:
        cost, node = heapq.heappop(queue)
        if cost != distances.get(node):
            continue
        if node == end:
            break
        for neighbour, seconds, _, way_id in adjacency.get(node, ()):
            if way_id == excluded_way:
                continue
            candidate = cost + seconds
            if candidate < distances.get(neighbour, float("inf")):
                distances[neighbour] = candidate
                previous[neighbour] = node
                heapq.heappush(queue, (candidate, neighbour))
    if end not in distances:
        return None
    path = [end]
    while path[-1] != start:
        path.append(previous[path[-1]])
    path.reverse()
    return path, distances[end]


def build_alternatives(nodes, ways, observed, limit=MAX_CANDIDATE_ROUTES):
    lookup = {str(item["osm_id"]): item for item in observed}
    adjacency = build_adjacency(nodes, ways, observed)
    candidates = []
    for way_id, way in ways.items():
        properties = lookup.get(way_id)
        if not properties or properties["sample_count"] < MIN_ROUTE_SAMPLES:
            continue
        length = properties["length_m"]
        if not 150 <= length <= 6000:
            continue
        node_ids = way["node_ids"]
        if node_ids[0] not in adjacency or node_ids[-1] not in adjacency:
            continue
        candidates.append((properties["congestion_index"], way_id, properties))
    candidates.sort(key=lambda item: (-item[0], -item[2]["sample_count"]))
    features = []
    for _, way_id, properties in candidates:
        way = ways[way_id]
        speed = properties["median_speed_kmh"]
        points = [nodes[node_id] for node_id in way["node_ids"]]
        direct_metres = sum(haversine(a, b) for a, b in zip(points, points[1:]))
        direct_seconds = direct_metres * 3.6 / max(speed, 1.0)
        alternative = dijkstra(adjacency, way["node_ids"][0], way["node_ids"][-1], excluded_way=way_id)
        if not alternative:
            continue
        path, alternative_seconds = alternative
        if alternative_seconds >= direct_seconds:
            continue
        coordinates = []
        for start, end in zip(path, path[1:]):
            edge = min(
                (item for item in adjacency[start] if item[0] == end),
                key=lambda item: item[1],
            )
            if not coordinates:
                coordinates.append(list(nodes[start]))
            coordinates.append(list(nodes[end]))
        item_properties = {
            "id": f"alternative/{way_id}",
            "blocked_way_id": int(way_id),
            "road_name": properties["name"] or way["name"],
            "samples": properties["sample_count"],
            "observed_speed_kmh": speed,
            "observed_congestion_index": properties["congestion_index"],
            "direct_distance_km": round(direct_metres / 1000, 2),
            "alternative_distance_km": round(
                sum(
                    min(item[2] for item in adjacency[start] if item[0] == end)
                    for start, end in zip(path, path[1:])
                ) / 1000,
                2,
            ),
            "direct_time_min": round(direct_seconds / 60, 2),
            "alternative_time_min": round(alternative_seconds / 60, 2),
            "time_saved_min": round((direct_seconds - alternative_seconds) / 60, 2),
            "basis": "shortest-time path excluding the observed road, weighted by observed speeds",
        }
        features.append(feature("LineString", coordinates, item_properties))
        if len(features) >= limit:
            break
    return feature_collection(features)


def build_framework(corridors, alternatives):
    top = corridors["features"][0]["properties"] if corridors["features"] else {}
    return {
        "purpose": "Evidence-only planning framework derived from observed probe speeds and OSM bus stops",
        "evidence_only": True,
        "excluded": [
            "capital cost estimates",
            "construction or programme schedules",
            "predicted ridership or travel-time savings beyond measured detours",
        ],
        "sequence": [
            {
                "step": 1,
                "name": "Confirm baseline",
                "action": "Validate current speeds and sample coverage with field counts before setting targets",
                "evidence": "roads_with_observed_speed.geojson and analysis_summary.json",
            },
            {
                "step": 2,
                "name": "Refine corridor design",
                "action": "Review ranked corridors against bus-stop coverage and road geometry",
                "evidence": "brt_corridor_candidates.geojson and osm_bus_stops.geojson",
            },
            {
                "step": 3,
                "name": "Check detour options",
                "action": "Use measured congestion-weighted alternatives during network disruption planning",
                "evidence": "alternative_routes.geojson",
            },
            {
                "step": 4,
                "name": "Monitor",
                "action": "Recompute the same indicators after interventions and compare to recorded baselines",
                "evidence": "repeat this pipeline with the same configuration",
            },
        ],
        "indicators": [
            {
                "name": "Median observed speed by road",
                "unit": "km/h",
                "baseline_source": "roads_with_observed_speed.geojson",
            },
            {
                "name": "Congestion index",
                "unit": "ratio",
                "baseline_source": "analysis_summary.json",
            },
            {
                "name": "Bus stops within 300 m of a corridor",
                "unit": "count",
                "baseline_source": "osm_bus_stops.geojson",
            },
            {
                "name": "Detour time difference",
                "unit": "minutes",
                "baseline_source": "alternative_routes.geojson",
            },
        ],
        "highest_priority_corridor": {
            "name": top.get("name", ""),
            "mean_congestion_index": top.get("mean_congestion_index"),
            "bus_stops_within_300m": top.get("bus_stops_within_300m"),
        },
        "limitations": [
            "bus stops are OSM point features and may omit informal stops",
            "detours assume all major roads are bidirectional and use observed speeds only where samples exist",
            "probe origins are mapped to major roads, so they do not represent full trajectories or all modes",
        ],
    }


def write_planning(sources=None):
    paths = list(sources) if sources else sorted(OSM_TILES.glob("osm_*.xml"))
    if not paths:
        raise FileNotFoundError("no OSM tile files found; run fetch-osm first")
    roads_path = DATA_PROCESSED / "roads_with_observed_speed.geojson"
    if not roads_path.exists():
        raise FileNotFoundError("observed roads not found; run build first")
    nodes, network = load_network(paths)
    stops = load_transit(paths)
    road_collection = read_geojson(roads_path)
    road_features = road_collection["features"]
    transit_target = DATA_PROCESSED / "osm_bus_stops.geojson"
    corridor_target = DATA_PROCESSED / "brt_corridor_candidates.geojson"
    route_target = DATA_PROCESSED / "alternative_routes.geojson"
    write_geojson(transit_geojson(stops), transit_target)
    corridors = build_brt_corridors(road_features, stops)
    write_geojson(corridors, corridor_target)
    alternatives = build_alternatives(
        nodes, network, [item["properties"] for item in road_features]
    )
    write_geojson(alternatives, route_target)
    framework = build_framework(corridors, alternatives)
    framework_target = OUTPUTS / "implementation_framework.json"
    framework_target.parent.mkdir(parents=True, exist_ok=True)
    with framework_target.open("w", encoding="utf-8") as handle:
        json.dump(framework, handle, indent=2, ensure_ascii=False, allow_nan=False)
    report = {
        "bus_stops": len(stops),
        "brt_candidates": len(corridors["features"]),
        "alternative_routes": len(alternatives["features"]),
        "framework": str(framework_target),
    }
    return report
