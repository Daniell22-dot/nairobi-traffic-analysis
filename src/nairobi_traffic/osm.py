import math
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

from .config import (
    DATA_PROCESSED,
    MAJOR_HIGHWAYS,
    OSM_API,
    OSM_TILE_SIZE,
    OSM_TILES,
    OSM_USER_AGENT,
    STUDY_BBOX,
)
from .geojson import feature, feature_collection, write_geojson


def tile_boxes(bbox=STUDY_BBOX, tile_size=OSM_TILE_SIZE):
    west, south, east, north = bbox
    boxes = []
    x = west
    while x < east:
        y = south
        while y < north:
            boxes.append((round(x, 6), round(y, 6), round(min(x + tile_size, east), 6), round(min(y + tile_size, north), 6)))
            y += tile_size
        x += tile_size
    return boxes


def tile_path(box, directory=OSM_TILES):
    return Path(directory) / "osm_{:.5f}_{:.5f}_{:.5f}_{:.5f}.xml".format(*box)


def _split_box(box):
    west, south, east, north = box
    middle_x = round((west + east) / 2, 6)
    middle_y = round((south + north) / 2, 6)
    return [
        (west, south, middle_x, middle_y),
        (middle_x, south, east, middle_y),
        (west, middle_y, middle_x, north),
        (middle_x, middle_y, east, north),
    ]


def fetch_osm(box, destination=None, retries=4):
    target = Path(destination) if destination else tile_path(box)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and target.stat().st_size > 0:
        return [target]
    query = urllib.parse.urlencode({"bbox": ",".join(f"{value:.6f}" for value in box)})
    request = urllib.request.Request(f"{OSM_API}?{query}", headers={"User-Agent": OSM_USER_AGENT})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                payload = response.read()
            if not payload.startswith(b"<?xml"):
                raise ValueError("OSM API returned non-XML content")
            target.write_bytes(payload)
            time.sleep(0.25)
            return [target]
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")
            if exc.code == 400 and "too many nodes" in detail:
                if box[2] - box[0] <= 0.001 or box[3] - box[1] <= 0.001:
                    raise RuntimeError(f"OSM tile {box} is too dense to download") from exc
                paths = []
                for part in _split_box(box):
                    paths.extend(fetch_osm(part, retries=retries))
                return paths
            if attempt == retries - 1:
                raise RuntimeError(f"failed to fetch OSM tile {box}: {exc}") from exc
            time.sleep(2 ** attempt)
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            if attempt == retries - 1:
                raise RuntimeError(f"failed to fetch OSM tile {box}: {exc}") from exc
            time.sleep(2 ** attempt)
    raise RuntimeError(f"failed to fetch OSM tile {box}")


def fetch_all_osm(bbox=STUDY_BBOX):
    paths = []
    for box in tile_boxes(bbox):
        paths.extend(fetch_osm(box))
    return paths


def haversine(a, b):
    radius = 6371000.0
    lat1, lon1 = math.radians(a[1]), math.radians(a[0])
    lat2, lon2 = math.radians(b[1]), math.radians(b[0])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    value = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(value))


def parse_osm_files(paths):
    ways = {}
    for path in paths:
        root = ET.parse(path).getroot()
        nodes = {}
        for node in root.findall("node"):
            try:
                nodes[node.attrib["id"]] = (float(node.attrib["lon"]), float(node.attrib["lat"]))
            except (KeyError, ValueError):
                continue
        for way in root.findall("way"):
            tags = {tag.attrib["k"]: tag.attrib["v"] for tag in way.findall("tag")}
            highway = tags.get("highway")
            if highway not in MAJOR_HIGHWAYS:
                continue
            way_id = way.attrib["id"]
            if way_id in ways:
                continue
            coordinates = [nodes[nd.attrib["ref"]] for nd in way.findall("nd") if nd.attrib.get("ref") in nodes]
            if len(coordinates) < 2:
                continue
            length = sum(haversine(a, b) for a, b in zip(coordinates, coordinates[1:]))
            ways[way_id] = {
                "osm_id": int(way_id),
                "highway": highway,
                "name": tags.get("name", ""),
                "ref": tags.get("ref", ""),
                "maxspeed": tags.get("maxspeed", ""),
                "lanes": tags.get("lanes", ""),
                "oneway": tags.get("oneway", ""),
                "length_m": round(length, 1),
                "coordinates": coordinates,
            }
    return ways


def roads_geojson(ways):
    features = []
    for way in ways.values():
        properties = {key: value for key, value in way.items() if key != "coordinates"}
        properties["id"] = f"way/{way['osm_id']}"
        features.append(feature("LineString", way["coordinates"], properties))
    return feature_collection(features)


def build_roads(paths=None, destination=None):
    sources = list(paths) if paths is not None else sorted(OSM_TILES.glob("osm_*.xml"))
    if not sources:
        raise FileNotFoundError("no OSM tile files found; run fetch-osm first")
    ways = parse_osm_files(sources)
    target = Path(destination) if destination else DATA_PROCESSED / "osm_major_roads.geojson"
    write_geojson(roads_geojson(ways), target)
    return target, len(ways)
