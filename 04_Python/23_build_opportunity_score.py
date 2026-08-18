import json
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point, LineString
from pathlib import Path


# ============================================================
# GRIDIQ — OPPORTUNITY SCORE
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

PUNE_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "Raw"
    / "Boundaries"
    / "pune-admin-wards_2017.geojson"
)

PCMC_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "Processed"
    / "PCMC_Wards_Corrected.geojson"
)

POI_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "Processed"
    / "pois_clean.csv"
)

CHARGER_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "Processed"
    / "chargers_clean.csv"
)

ROAD_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "Raw"
    / "Roads"
    / "major_roads_raw.json"
)

OUTPUT_DIR = PROJECT_ROOT / "02_Data" / "Processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = (
    OUTPUT_DIR
    / "gridiq_opportunity_score.csv"
)


# ============================================================
# 1. LOAD SPATIAL UNITS
# ============================================================

print("\nLoading spatial units...")

pune = gpd.read_file(PUNE_FILE)
pcmc = gpd.read_file(PCMC_FILE)

pune["area"] = "Pune"
pcmc["area"] = "PCMC"

pune["spatial_unit_id"] = [
    f"PUNE_{i:02d}"
    for i in range(1, len(pune) + 1)
]

pcmc["spatial_unit_id"] = [
    f"PCMC_{i:02d}"
    for i in range(1, len(pcmc) + 1)
]

units = pd.concat(
    [pune, pcmc],
    ignore_index=True
)

units = gpd.GeoDataFrame(
    units,
    geometry="geometry",
    crs=pune.crs
).to_crs("EPSG:4326")


# ============================================================
# 2. COMMERCIAL ACTIVITY
# ============================================================

print("Processing commercial activity...")

pois = pd.read_csv(POI_FILE)

poi_gdf = gpd.GeoDataFrame(
    pois,
    geometry=gpd.points_from_xy(
        pois["longitude"],
        pois["latitude"]
    ),
    crs="EPSG:4326"
)

# Keep only POIs inside study units
poi_join = gpd.sjoin(
    poi_gdf,
    units[
        [
            "spatial_unit_id",
            "area",
            "geometry"
        ]
    ],
    how="inner",
    predicate="within"
)

# Prevent double counting caused by overlapping boundaries
poi_join = poi_join.drop_duplicates(
    subset=["osm_type", "osm_id"]
)

poi_counts = (
    poi_join
    .groupby(
        [
            "spatial_unit_id",
            "area",
            "category"
        ]
    )
    .size()
    .reset_index(name="count")
)

poi_matrix = (
    poi_counts
    .pivot_table(
        index=["spatial_unit_id", "area"],
        columns="category",
        values="count",
        fill_value=0
    )
    .reset_index()
)

for category in [
    "restaurant",
    "office",
    "mall",
    "hotel"
]:

    if category not in poi_matrix.columns:
        poi_matrix[category] = 0


poi_matrix = poi_matrix.rename(
    columns={
        "restaurant": "restaurant_count",
        "office": "office_count",
        "mall": "mall_count",
        "hotel": "hotel_count",
    }
)

units = units.merge(
    poi_matrix,
    on=["spatial_unit_id", "area"],
    how="left"
)

for column in [
    "restaurant_count",
    "office_count",
    "mall_count",
    "hotel_count"
]:

    units[column] = units[column].fillna(0)


# Commercial activity weighted score
units["commercial_raw"] = (
    units["office_count"] * 0.30
    + units["mall_count"] * 0.30
    + units["hotel_count"] * 0.20
    + units["restaurant_count"] * 0.20
)


# ============================================================
# 3. EXISTING DC CHARGERS
# ============================================================

print("Processing existing DC chargers...")

chargers = pd.read_csv(CHARGER_FILE)

charger_gdf = gpd.GeoDataFrame(
    chargers,
    geometry=gpd.points_from_xy(
        chargers["longitude"],
        chargers["latitude"]
    ),
    crs="EPSG:4326"
)

charger_join = gpd.sjoin(
    charger_gdf,
    units[
        [
            "spatial_unit_id",
            "geometry"
        ]
    ],
    how="inner",
    predicate="within"
)

# Count unique stations, not connector records
charger_counts = (
    charger_join
    .drop_duplicates(subset=["station_id"])
    .groupby("spatial_unit_id")
    .size()
    .rename("dc_station_count")
)

units = units.merge(
    charger_counts,
    on="spatial_unit_id",
    how="left"
)

units["dc_station_count"] = (
    units["dc_station_count"]
    .fillna(0)
)


# ============================================================
# 4. ROAD ACCESSIBILITY
# ============================================================

print("Processing road accessibility...")

with open(
    ROAD_FILE,
    "r",
    encoding="utf-8"
) as file:

    road_data = json.load(file)


road_rows = []

road_weights = {
    "motorway": 1.00,
    "trunk": 1.00,
    "primary": 0.85,
    "secondary": 0.70,
    "tertiary": 0.50,
}


for element in road_data.get("elements", []):

    tags = element.get("tags") or {}

    road_type = tags.get("highway")

    if road_type not in road_weights:
        continue

    geometry = element.get("geometry")

    if not geometry or len(geometry) < 2:
        continue

    coordinates = [
        (
            point["lon"],
            point["lat"]
        )
        for point in geometry
    ]

    try:

        line = LineString(coordinates)

        # Use midpoint to assign road segment
        midpoint = line.interpolate(
            0.5,
            normalized=True
        )

        road_rows.append({
            "road_type": road_type,
            "weight": road_weights[road_type],
            "geometry": midpoint
        })

    except Exception:
        continue


roads = gpd.GeoDataFrame(
    road_rows,
    geometry="geometry",
    crs="EPSG:4326"
)

road_join = gpd.sjoin(
    roads,
    units[
        [
            "spatial_unit_id",
            "geometry"
        ]
    ],
    how="inner",
    predicate="within"
)

accessibility = (
    road_join
    .groupby("spatial_unit_id")["weight"]
    .sum()
    .rename("accessibility_raw")
)

units = units.merge(
    accessibility,
    on="spatial_unit_id",
    how="left"
)

units["accessibility_raw"] = (
    units["accessibility_raw"]
    .fillna(0)
)


# ============================================================
# 5. EV DEMAND
# ============================================================

print("Applying EV demand proxy...")

# RTO-level demand signal
# MH12 = Pune
# MH14 = PCMC

units["ev_demand_raw"] = units["area"].map({
    "Pune": 4512,
    "PCMC": 2317
})


# ============================================================
# 6. NORMALIZATION FUNCTION
# ============================================================

def min_max(series):

    minimum = series.min()
    maximum = series.max()

    if maximum == minimum:
        return pd.Series(
            [50.0] * len(series),
            index=series.index
        )

    return (
        (series - minimum)
        / (maximum - minimum)
        * 100
    )


# ============================================================
# 7. NORMALIZED SCORES
# ============================================================

units["ev_demand_score"] = min_max(
    units["ev_demand_raw"]
)

units["commercial_score"] = min_max(
    units["commercial_raw"]
)

units["accessibility_score"] = min_max(
    units["accessibility_raw"]
)


# Supply gap:
# More existing stations = lower opportunity.
# Therefore invert the normalized supply score.

supply_score = min_max(
    units["dc_station_count"]
)

units["supply_gap_score"] = 100 - supply_score


# ============================================================
# 8. FINAL OPPORTUNITY SCORE
# ============================================================

units["opportunity_score"] = (
    units["commercial_score"] * 0.40
    + units["accessibility_score"] * 0.35
    + units["supply_gap_score"] * 0.25
)

# ============================================================
# 9. RANK
# ============================================================

units = units.sort_values(
    "opportunity_score",
    ascending=False
).reset_index(drop=True)

units["rank"] = (
    units.index + 1
)


# ============================================================
# 10. SAVE
# ============================================================

output_columns = [
    "rank",
    "spatial_unit_id",
    "area",
    "ev_demand_raw",
    "restaurant_count",
    "office_count",
    "mall_count",
    "hotel_count",
    "commercial_raw",
    "dc_station_count",
    "accessibility_raw",
    "ev_demand_score",
    "commercial_score",
    "accessibility_score",
    "supply_gap_score",
    "opportunity_score",
]


units[output_columns].to_csv(
    OUTPUT_FILE,
    index=False
)


# ============================================================
# 11. REPORT
# ============================================================

print("\n" + "=" * 70)
print("GRIDIQ — OPPORTUNITY SCORE COMPLETE")
print("=" * 70)

print(
    f"Spatial units analyzed: {len(units)}"
)

print(
    f"Total DC stations: "
    f"{int(units['dc_station_count'].sum())}"
)

print(
    "\nTOP 10 OPPORTUNITY ZONES"
)

print(
    units[
        [
            "rank",
            "spatial_unit_id",
            "area",
            "opportunity_score",
            "dc_station_count",
            "commercial_raw",
            "accessibility_raw"
        ]
    ]
    .head(10)
    .to_string(index=False)
)

print("\nSaved:")
print(OUTPUT_FILE)