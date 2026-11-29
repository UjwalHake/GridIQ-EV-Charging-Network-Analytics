"""Central configuration and model constants for the GridIQ Pune pipeline."""

from pathlib import Path

# Repository paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "02_Data"
RAW_DIR = DATA_DIR / "Raw"
PROCESSED_DIR = DATA_DIR / "Processed"

PUNE_BOUNDARY_FILE = RAW_DIR / "Boundaries" / "pune-electoral-wards_2022.geojson"
PUNE_2017_BOUNDARY_FILE = RAW_DIR / "Boundaries" / "pune-admin-wards_2017.geojson"
PCMC_BOUNDARY_FILE = PROCESSED_DIR / "PCMC_Wards_Corrected.geojson"

OCM_RAW_FILE = RAW_DIR / "DC_Charging" / "openchargemap_raw.json"
OSM_CHARGING_RAW_FILE = RAW_DIR / "DC_Charging" / "osm_charging_stations_raw.json"
POIS_RAW_DIR = RAW_DIR / "POIs"
CAFES_FASTFOOD_RAW_FILE = POIS_RAW_DIR / "cafes_fastfood_raw.json"
PARKING_RAW_FILE = POIS_RAW_DIR / "parking_raw.json"
ROADS_RAW_FILE = RAW_DIR / "Roads" / "major_roads_raw.json"

# Spatial reference systems
WGS84_CRS = "EPSG:4326"
# UTM Zone 43N covers Pune (~73.8E) so distances and areas are accurate in metres
PROJECTED_CRS = "EPSG:32643"

# Pune city-wide bounding fallback (used only as an initial map center if empty)
PUNE_CENTER_LATLON = (18.5204, 73.8567)

# Study-scope rules
EXPECTED_PUNE_WARD_COUNT = 58
FAST_CHARGER_MIN_KW = 50.0
SUPPLY_CATCHMENT_KM = 3.0
OSM_MATCH_DEDUP_M = 150.0
OSM_UNVERIFIED_CAR_PROXY_KW = 22.0

# Driver component weights (must sum to 1.0)
FACTOR_WEIGHTS = {
    "commercial": 0.40,
    "accessibility": 0.35,
    "supply_gap": 0.25,
}

# Commercial POI category weights (must sum to 1.0)
# Restaurants, cafes, and fast food share the food/beverage dwell weight (0.20)
POI_CATEGORY_WEIGHTS = {
    "office": 0.30,
    "mall": 0.30,
    "hotel": 0.20,
    "food_beverage": 0.20,
}

FOOD_BEVERAGE_CATEGORIES = ("restaurant", "cafe", "fast_food")

# OpenStreetMap highway class weights applied to intersected road length (km)
ROAD_CLASS_WEIGHTS = {
    "motorway": 1.00,
    "trunk": 1.00,
    "primary": 0.85,
    "secondary": 0.70,
    "tertiary": 0.50,
}

# Raw POI JSON filename -> normalized category rules
POI_RAW_FILES = {
    "malls_raw.json": "mall",
    "restaurants_raw.json": "restaurant",
    "offices_raw.json": "office",
    "hotels_raw.json": "hotel",
}

# Phase 2 wide deterministic weight grid (0.10 to 0.80, step 0.10; 36 scenarios)
WIDE_SENSITIVITY_GRID = (0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80)

# Phase 2 Monte Carlo weight sampling parameters
MONTE_CARLO_RUNS = 1000
MONTE_CARLO_SEED = 42
MONTE_CARLO_ALPHA = (3.0, 3.0, 3.0)

# Equal-area hexagonal grid parameters for unit-of-analysis robustness check
HEX_RADIUS_M = 680.0  # ~1.20 sq km full hexagon
HEX_MIN_COVERAGE_FRAC = 0.50
