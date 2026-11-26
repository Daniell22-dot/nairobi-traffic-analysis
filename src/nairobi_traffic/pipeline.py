import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import osm, planning, trips, web
from .analysis import write_analysis
from .config import (
    DATA_PROCESSED,
    HOURLY_DIR,
    MATCH_RADIUS_M,
    MENDELEY_DATASET_ID,
    OSM_API,
    OUTPUTS,
    STUDY_BBOX,
    STUDY_NAME,
    VALIDATION_BUFFER_DEGREES,
)
from .geojson import validate_geojson


def _write_json(data, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False, allow_nan=False)


def command_fetch_osm(_args):
    paths = osm.fetch_all_osm()
    print(f"OSM tiles ready: {len(paths)}")


def command_fetch_trips(_args):
    paths = trips.fetch_trips()
    print(f"GPS trip files ready: {len(paths)}")


def command_build(_args):
    tile_paths = sorted(osm.OSM_TILES.glob("osm_*.xml"))
    if not tile_paths:
        raise SystemExit("no OSM tiles found; run fetch-osm first")
    ways = osm.parse_osm_files(tile_paths)
    if not ways:
        raise SystemExit("no major roads parsed from OSM tiles")
    osm.write_geojson(osm.roads_geojson(ways), DATA_PROCESSED / "osm_major_roads.geojson")
    observed, rejected = trips.load_trips()
    if not observed:
        raise SystemExit("no valid GPS trips found; run fetch-trips first")
    trips.write_trips(observed)
    cells = trips.grid_aggregates(observed)
    trips.write_grid(cells)
    analysis_report = write_analysis(ways, observed)
    summary = {
        "project": "Nairobi Traffic Analysis",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "study_area": {
            "name": STUDY_NAME,
            "bbox_wgs84": list(STUDY_BBOX),
            "crs": "WGS 84 (EPSG:4326, GeoJSON CRS84)",
        },
        "data_sources": [
            {
                "name": "OpenStreetMap major road network",
                "provider": "OpenStreetMap contributors",
                "access": OSM_API,
                "license": "ODbL 1.0",
                "extract_timestamp": "from data/raw/osm_tiles/*.xml",
            },
            {
                "name": "Nairobi boda-boda GPS trips, 2023",
                "provider": "Kitetu, Mbutura, Stratford & Booysen",
                "doi": "10.17632/nv3rkn24zv.1",
                "license": "CC BY 4.0",
                "dataset_id": MENDELEY_DATASET_ID,
            },
        ],
        "method": {
            "road_filter": "OSM ways tagged highway=motorway|trunk|primary|secondary|tertiary and link classes",
            "trip_match": f"trip origin snapped to nearest major road within {MATCH_RADIUS_M} m",
            "aggregation": "median observed speed per road and hour of day",
            "congestion_index": "max(0, 1 - median_speed / reference_speed)",
        },
        "assumptions": [
            "OSM ways with no numeric maxspeed use a default reference speed by road class",
            "congestion bands are project definitions, not calibrated policy thresholds",
            "speeds describe motorcycle-taxi probe vehicles, not all road users",
        ],
        "limitations": [
            "probe data covers November and December 2023 only",
            "origins are map-matched, not full trajectories, so corridor attribution is approximate",
            "no field traffic counts, signal timing or road incident data are included",
        ],
        "ingest_rejections": rejected,
        "results": analysis_report,
    }
    _write_json(summary, OUTPUTS / "analysis_summary.json")
    print(f"roads: {len(ways)}, trips: {len(observed)}, matched: {analysis_report['matched_trips']}")


def command_validate(_args):
    paths = sorted(DATA_PROCESSED.glob("*.geojson")) + sorted(HOURLY_DIR.glob("*.geojson"))
    if not paths:
        raise SystemExit("no GeoJSON outputs found; run build first")
    results = [
        validate_geojson(path, STUDY_BBOX, VALIDATION_BUFFER_DEGREES) for path in paths
    ]
    report = {
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "files_checked": len(results),
        "all_valid": all(item["valid"] for item in results),
        "results": results,
    }
    _write_json(report, OUTPUTS / "validation_report.json")
    print(f"validated {len(results)} files; all_valid={report['all_valid']}")
    if not report["all_valid"]:
        for item in results:
            if not item["valid"]:
                print(item["path"], item["errors"][:3], file=sys.stderr)
        raise SystemExit(1)


def command_plan(_args):
    report = planning.write_planning()
    print(
        f"planning: {report['bus_stops']} bus stops, "
        f"{report['brt_candidates']} BRT candidates, "
        f"{report['alternative_routes']} alternatives"
    )


def command_publish_web(_args):
    target, roads, observations = web.publish_web()
    print(f"dashboard data: {target} ({roads} roads, {observations} hourly observations)")


def command_all(args):
    command_fetch_osm(args)
    command_fetch_trips(args)
    command_build(args)
    command_plan(args)
    command_validate(args)
    command_publish_web(args)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Nairobi traffic analysis pipeline")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("fetch-osm", help="download OSM road tiles")
    subparsers.add_parser("fetch-trips", help="download open GPS trip data")
    subparsers.add_parser("build", help="build QGIS-ready layers and reports")
    subparsers.add_parser("plan", help="build BRT, bus-stop and detour planning layers")
    subparsers.add_parser("validate", help="validate every generated GeoJSON")
    subparsers.add_parser("publish-web", help="build compact dashboard data")
    subparsers.add_parser("all", help="run fetch, build, plan, validate and publish")
    args = parser.parse_args(argv)
    commands = {
        "fetch-osm": command_fetch_osm,
        "fetch-trips": command_fetch_trips,
        "build": command_build,
        "plan": command_plan,
        "validate": command_validate,
        "publish-web": command_publish_web,
        "all": command_all,
    }
    commands[args.command](args)


if __name__ == "__main__":
    main()
