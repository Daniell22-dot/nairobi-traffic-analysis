import json
from pathlib import Path

from .config import DATA_PROCESSED, HOURLY_DIR, OUTPUTS, ROOT


def _simplify(coordinates):
    result = []
    for point in coordinates:
        rounded = [round(point[0], 5), round(point[1], 5)]
        if not result or rounded != result[-1]:
            result.append(rounded)
    return result


def _read_geojson(path):
    with Path(path).open(encoding="utf-8") as handle:
        return json.load(handle)


def build_payload(summary_path, roads_path, hourly_directory):
    with Path(summary_path).open(encoding="utf-8") as handle:
        summary = json.load(handle)
    roads = []
    for item in _read_geojson(roads_path)["features"]:
        properties = item["properties"]
        roads.append(
            {
                "id": properties["id"],
                "name": properties["name"] or properties["highway"],
                "highway": properties["highway"],
                "coordinates": _simplify(item["geometry"]["coordinates"]),
                "speed": properties["median_speed_kmh"],
                "index": properties["congestion_index"],
                "class": properties["congestion_class"],
                "samples": properties["sample_count"],
                "peak_hour": properties["peak_hour"],
            }
        )
    hourly = {}
    for path in sorted(Path(hourly_directory).glob("hourly_congestion_*.geojson")):
        hour = path.stem.rsplit("_", 1)[-1]
        values = {}
        for item in _read_geojson(path)["features"]:
            properties = item["properties"]
            values[properties["id"]] = {
                "speed": properties["hourly_median_speed_kmh"],
                "index": properties["hourly_congestion_index"],
                "class": properties["hourly_congestion_class"],
                "samples": properties["hourly_sample_count"],
            }
        hourly[hour] = values
    results = summary.get("results", {})
    return {
        "meta": {
            "generated_at_utc": summary.get("generated_at_utc"),
            "study_area": summary.get("study_area"),
            "data_sources": summary.get("data_sources", []),
            "method": summary.get("method", {}),
            "assumptions": summary.get("assumptions", []),
            "limitations": summary.get("limitations", []),
            "matched_trips": results.get("matched_trips", 0),
            "unmatched_trips": results.get("unmatched_trips", 0),
            "roads_with_observations": results.get("roads_with_observations", 0),
            "hourly_feature_counts": results.get("hourly_feature_counts", {}),
        },
        "roads": roads,
        "hourly": hourly,
        "corridors": results.get("corridors", []),
    }


def _compact_geometry(item):
    geometry = item["geometry"]
    if geometry["type"] == "MultiLineString":
        coordinates = [_simplify(line) for line in geometry["coordinates"]]
    elif geometry["type"] == "Point":
        coordinates = _simplify([geometry["coordinates"]])[0]
    else:
        coordinates = _simplify(geometry["coordinates"])
    return {"type": geometry["type"], "coordinates": coordinates}


def _compact_features(path):
    source = Path(path)
    if not source.exists():
        return []
    features = []
    for item in _read_geojson(source)["features"]:
        features.append(
            {
                "id": item.get("id", ""),
                "properties": item["properties"],
                "geometry": _compact_geometry(item),
            }
        )
    return features


def build_planning_payload():
    framework_path = OUTPUTS / "implementation_framework.json"
    framework = {}
    if framework_path.exists():
        with framework_path.open(encoding="utf-8") as handle:
            framework = json.load(handle)
    return {
        "bus_stops": _compact_features(DATA_PROCESSED / "osm_bus_stops.geojson"),
        "corridors": _compact_features(DATA_PROCESSED / "brt_corridor_candidates.geojson"),
        "routes": _compact_features(DATA_PROCESSED / "alternative_routes.geojson"),
        "framework": framework,
    }


def write_payload(payload, destination):
    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return target


def publish_web():
    payload = build_payload(
        OUTPUTS / "analysis_summary.json",
        DATA_PROCESSED / "roads_with_observed_speed.geojson",
        HOURLY_DIR,
    )
    target = write_payload(payload, ROOT / "web" / "data" / "dashboard.json")
    planning_target = write_payload(
        build_planning_payload(), ROOT / "web" / "data" / "planning.json"
    )
    print(f"planning data: {planning_target}")
    return target, len(payload["roads"]), sum(len(values) for values in payload["hourly"].values())
