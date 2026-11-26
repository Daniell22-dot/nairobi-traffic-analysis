import csv
import hashlib
import json
import statistics
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import date
from pathlib import Path

from .config import (
    DATA_PROCESSED,
    DATA_RAW,
    GRID_CELL_DEGREES,
    MAX_SPEED_KMH,
    MENDELEY_API,
    MENDELEY_DATASET_ID,
    MENDELEY_FILES,
    MIN_SPEED_KMH,
    STUDY_BBOX,
    TRIP_FIELDS,
)
from .geojson import feature, feature_collection, write_geojson


def download_url(file_id, filename):
    query = urllib.parse.urlencode({"filename": filename})
    url = f"{MENDELEY_API}/{MENDELEY_DATASET_ID}/files/{file_id}?{query}"
    request = urllib.request.Request(url, headers={"User-Agent": "NairobiTrafficProject/0.1"})
    with urllib.request.urlopen(request, timeout=60) as response:
        payload = json.load(response)
    return payload["content_details"]["download_url"]


def fetch_trips():
    DATA_RAW.mkdir(parents=True, exist_ok=True)
    downloaded = []
    for filename, file_id in MENDELEY_FILES.items():
        target = DATA_RAW / filename
        if target.exists() and target.stat().st_size > 0:
            downloaded.append(target)
            continue
        url = download_url(file_id, filename)
        request = urllib.request.Request(url, headers={"User-Agent": "NairobiTrafficProject/0.1"})
        with urllib.request.urlopen(request, timeout=240) as response:
            payload = response.read()
        target.write_bytes(payload)
        downloaded.append(target)
    return downloaded


def _in_bbox(lon, lat, bbox):
    west, south, east, north = bbox
    return west <= lon <= east and south <= lat <= north


def load_trips(paths=None, bbox=STUDY_BBOX):
    sources = list(paths) if paths is not None else [DATA_RAW / name for name in MENDELEY_FILES]
    trips = []
    rejected = defaultdict(int)
    for path in sources:
        if not Path(path).exists():
            rejected["missing_file"] += 1
            continue
        with Path(path).open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames and set(TRIP_FIELDS) - set(reader.fieldnames):
                rejected["unexpected_schema"] += 1
                continue
            for row in reader:
                try:
                    lat = float(row["start_lat"])
                    lon = float(row["start_lon"])
                except (KeyError, TypeError, ValueError):
                    rejected["missing_coordinate"] += 1
                    continue
                if not _in_bbox(lon, lat, bbox):
                    rejected["outside_study_area"] += 1
                    continue
                try:
                    speed = float(row["avg_speed_kmh"])
                    moving_speed = float(row["avg_moving_speed_kmh"])
                    maximum = float(row["max_speed_kmh"])
                except (KeyError, TypeError, ValueError):
                    rejected["missing_speed"] += 1
                    continue
                if not (MIN_SPEED_KMH <= speed <= MAX_SPEED_KMH):
                    rejected["speed_out_of_range"] += 1
                    continue
                try:
                    start_date = date.fromisoformat(row["start_date"])
                    hour = int(row["start_time"][:2])
                except (KeyError, TypeError, ValueError):
                    rejected["bad_timestamp"] += 1
                    continue
                if hour not in range(24):
                    rejected["bad_timestamp"] += 1
                    continue
                user_hash = hashlib.sha256(row["user_id"].encode("utf-8")).hexdigest()[:12]
                trips.append(
                    {
                        "id": f"{Path(path).stem}:{len(trips)}",
                        "rider_hash": user_hash,
                        "date": start_date.isoformat(),
                        "weekday": start_date.weekday(),
                        "hour": hour,
                        "longitude": lon,
                        "latitude": lat,
                        "end_longitude": float(row["end_lon"]) if row["end_lon"] else None,
                        "end_latitude": float(row["end_lat"]) if row["end_lat"] else None,
                        "speed_kmh": speed,
                        "moving_speed_kmh": moving_speed,
                        "max_speed_kmh": maximum,
                        "distance_km": float(row["distance_km"]) if row["distance_km"] else None,
                        "duration_min": float(row["duration_min"]) if row["duration_min"] else None,
                        "source": Path(path).name,
                    }
                )
    return trips, dict(rejected)


def trips_geojson(trips):
    features = []
    for trip in trips:
        properties = dict(trip)
        properties["id"] = trip["id"]
        features.append(feature("Point", [trip["longitude"], trip["latitude"]], properties))
    return feature_collection(features)


def write_trips(trips, destination=None):
    target = Path(destination) if destination else DATA_PROCESSED / "observed_trip_speeds.geojson"
    write_geojson(trips_geojson(trips), target)
    return target


def grid_aggregates(trips, cell=GRID_CELL_DEGREES):
    buckets = defaultdict(list)
    for trip in trips:
        key = (int(trip["longitude"] / cell), int(trip["latitude"] / cell), trip["hour"])
        buckets[key].append(trip["speed_kmh"])
    west, south, east, north = STUDY_BBOX
    rows = []
    for (ix, iy, hour), speeds in buckets.items():
        longitude = min(max((ix + 0.5) * cell, west), east)
        latitude = min(max((iy + 0.5) * cell, south), north)
        rows.append(
            {
                "id": f"cell/{ix}/{iy}/{hour:02d}",
                "longitude": round(longitude, 6),
                "latitude": round(latitude, 6),
                "hour": hour,
                "sample_count": len(speeds),
                "median_speed_kmh": round(statistics.median(speeds), 2),
                "min_speed_kmh": round(min(speeds), 2),
                "max_speed_kmh": round(max(speeds), 2),
            }
        )
    return sorted(rows, key=lambda row: (-row["sample_count"], row["id"]))


def grid_geojson(rows):
    features = []
    for row in rows:
        properties = dict(row)
        properties["id"] = row["id"]
        features.append(feature("Point", [row["longitude"], row["latitude"]], properties))
    return feature_collection(features)


def write_grid(rows, destination=None):
    target = Path(destination) if destination else DATA_PROCESSED / "observed_speed_cells.geojson"
    write_geojson(grid_geojson(rows), target)
    return target
