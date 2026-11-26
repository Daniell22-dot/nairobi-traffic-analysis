from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"
OSM_TILES = DATA_RAW / "osm_tiles"
HOURLY_DIR = DATA_PROCESSED / "hourly"

STUDY_NAME = "Nairobi metro core"
STUDY_BBOX = (36.78, -1.33, 36.88, -1.24)
OSM_TILE_SIZE = 0.02
OSM_API = "https://api.openstreetmap.org/api/0.6/map"
OSM_USER_AGENT = "NairobiTrafficProject/0.1 (open research pipeline)"

MAJOR_HIGHWAYS = (
    "motorway",
    "motorway_link",
    "trunk",
    "trunk_link",
    "primary",
    "primary_link",
    "secondary",
    "secondary_link",
    "tertiary",
)

DEFAULT_REFERENCE_SPEED = {
    "motorway": 80.0,
    "motorway_link": 60.0,
    "trunk": 60.0,
    "trunk_link": 50.0,
    "primary": 50.0,
    "primary_link": 40.0,
    "secondary": 50.0,
    "secondary_link": 40.0,
    "tertiary": 40.0,
}

CONGESTION_BANDS = (
    (0.85, "Free flow"),
    (0.65, "Moderate"),
    (0.45, "Heavy"),
    (0.0, "Severe"),
)

MENDELEY_DATASET_ID = "nv3rkn24zv"
MENDELEY_API = "https://data.mendeley.com/public-api/datasets"
MENDELEY_FILES = {
    "baseline_ice_trips.csv": "1e9a2b25-bba9-4904-8e19-1cdbb7598a88",
    "transition_ice_trips.csv": "92eadb30-b49f-4f22-8fa9-51740cccd6d1",
    "transition_ev_trips.csv": "59dd7e34-7872-48a8-812c-c755387ecaf9",
}
TRIP_FIELDS = (
    "user_id",
    "start_date",
    "start_time",
    "end_date",
    "end_time",
    "duration_min",
    "distance_km",
    "idle_time_min",
    "start_lat",
    "start_lon",
    "end_lat",
    "end_lon",
    "avg_speed_kmh",
    "avg_moving_speed_kmh",
    "max_speed_kmh",
)
MIN_SPEED_KMH = 1.0
MAX_SPEED_KMH = 130.0
MATCH_RADIUS_M = 150.0
GRID_CELL_DEGREES = 0.005
VALIDATION_BUFFER_DEGREES = 0.02
