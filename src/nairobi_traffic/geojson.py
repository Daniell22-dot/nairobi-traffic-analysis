import json
import math
from pathlib import Path


def feature_collection(features):
    return {"type": "FeatureCollection", "features": features}


def feature(geometry_type, coordinates, properties):
    return {
        "type": "Feature",
        "geometry": {"type": geometry_type, "coordinates": coordinates},
        "properties": properties,
        "id": str(properties.get("id", "")),
    }


def write_geojson(data, path):
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def _validate_coordinate(value, index, lat):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"coordinate at {index} is not numeric")
    if not math.isfinite(value):
        raise ValueError(f"coordinate at {index} is not finite")
    limit = 90.0 if lat else 180.0
    if abs(value) > limit:
        raise ValueError(f"coordinate at {index} outside valid range")


def _validate_geometry(geometry, index, bbox):
    if not isinstance(geometry, dict):
        raise ValueError(f"feature {index} has no geometry object")
    kind = geometry.get("type")
    coordinates = geometry.get("coordinates")
    if kind == "Point":
        positions = [coordinates]
    elif kind == "LineString":
        positions = coordinates
        if not isinstance(positions, list) or len(positions) < 2:
            raise ValueError(f"feature {index} LineString needs at least 2 positions")
    elif kind == "MultiLineString":
        if not isinstance(coordinates, list) or not coordinates:
            raise ValueError(f"feature {index} MultiLineString needs at least 1 line")
        for line in coordinates:
            if not isinstance(line, list) or len(line) < 2:
                raise ValueError(f"feature {index} MultiLineString line needs at least 2 positions")
        positions = [position for line in coordinates for position in line]
    else:
        raise ValueError(f"feature {index} has unsupported geometry type {kind!r}")
    for position in positions:
        if not isinstance(position, list) or len(position) != 2:
            raise ValueError(f"feature {index} has invalid position")
        _validate_coordinate(position[0], index, False)
        _validate_coordinate(position[1], index, True)
        if bbox:
            west, south, east, north = bbox
            if not (west <= position[0] <= east and south <= position[1] <= north):
                raise ValueError(f"feature {index} position outside study area")


def validate_geojson(path, bbox=None, buffer=0.0):
    source = Path(path)
    result = {"path": str(source), "exists": source.exists(), "valid": False, "features": 0, "errors": []}
    if not source.exists():
        result["errors"].append("file not found")
        return result
    try:
        with source.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        result["errors"].append(f"invalid JSON: {exc}")
        return result
    if data.get("type") != "FeatureCollection":
        result["errors"].append("top-level type is not FeatureCollection")
        return result
    features = data.get("features")
    if not isinstance(features, list):
        result["errors"].append("features is not a list")
        return result
    result["features"] = len(features)
    if bbox and buffer:
        west, south, east, north = bbox
        bbox = (west - buffer, south - buffer, east + buffer, north + buffer)
        result["validation_bbox"] = list(bbox)
    for index, item in enumerate(features):
        try:
            if item.get("type") != "Feature":
                raise ValueError("item type is not Feature")
            properties = item.get("properties")
            if not isinstance(properties, dict):
                raise ValueError("properties is not an object")
            for key, value in properties.items():
                if isinstance(value, float) and not math.isfinite(value):
                    raise ValueError(f"property {key} is not finite")
            _validate_geometry(item.get("geometry"), index, bbox)
        except ValueError as exc:
            if len(result["errors"]) < 20:
                result["errors"].append(str(exc))
    result["valid"] = not result["errors"]
    return result
