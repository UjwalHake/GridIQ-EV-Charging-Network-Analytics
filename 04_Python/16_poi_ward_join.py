import geopandas as gpd
import pandas as pd
from pathlib import Path


# ============================================================
# GRIDIQ — POI → SPATIAL UNIT JOIN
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

OUTPUT_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "Processed"
    / "poi_spatial_units.csv"
)


# ------------------------------------------------------------
# Load boundaries
# ------------------------------------------------------------

pune = gpd.read_file(PUNE_FILE)
pcmc = gpd.read_file(PCMC_FILE)

pune["area"] = "Pune"
pcmc["area"] = "PCMC"

# Create unique spatial-unit IDs
pune["spatial_unit_id"] = [
    f"PUNE_{i:02d}"
    for i in range(1, len(pune) + 1)
]

pcmc["spatial_unit_id"] = [
    f"PCMC_{i:02d}"
    for i in range(1, len(pcmc) + 1)
]


# ------------------------------------------------------------
# Combine boundaries
# ------------------------------------------------------------

boundaries = pd.concat(
    [pune, pcmc],
    ignore_index=True
)

boundaries = gpd.GeoDataFrame(
    boundaries,
    geometry="geometry",
    crs=pune.crs
)


# ------------------------------------------------------------
# Load POIs
# ------------------------------------------------------------

pois = pd.read_csv(POI_FILE)

poi_gdf = gpd.GeoDataFrame(
    pois,
    geometry=gpd.points_from_xy(
        pois["longitude"],
        pois["latitude"]
    ),
    crs="EPSG:4326"
)

boundaries = boundaries.to_crs("EPSG:4326")


# ------------------------------------------------------------
# Spatial join
# ------------------------------------------------------------

joined = gpd.sjoin(
    poi_gdf,
    boundaries[
        [
            "spatial_unit_id",
            "area",
            "geometry"
        ]
    ],
    how="inner",
    predicate="within"
)


# ------------------------------------------------------------
# Summary
# ------------------------------------------------------------

print("\n" + "=" * 60)
print("GRIDIQ — POI SPATIAL JOIN")
print("=" * 60)

print(f"Input POIs:        {len(poi_gdf)}")
print(f"Joined POIs:       {len(joined)}")
print(f"Unassigned POIs:   {len(poi_gdf) - len(joined)}")

print("\nPOIs by area:")

print(
    joined["area"]
    .value_counts()
)


print("\nPOIs by category:")

print(
    joined["category"]
    .value_counts()
)


# ------------------------------------------------------------
# Create count table
# ------------------------------------------------------------

counts = (
    joined
    .groupby(
        [
            "spatial_unit_id",
            "area",
            "category"
        ]
    )
    .size()
    .reset_index(name="poi_count")
)


# ------------------------------------------------------------
# Pivot categories
# ------------------------------------------------------------

activity = (
    counts
    .pivot_table(
        index=[
            "spatial_unit_id",
            "area"
        ],
        columns="category",
        values="poi_count",
        fill_value=0
    )
    .reset_index()
)


# Ensure all categories exist
for category in [
    "restaurant",
    "office",
    "mall",
    "hotel"
]:

    if category not in activity.columns:
        activity[category] = 0


# ------------------------------------------------------------
# Rename columns
# ------------------------------------------------------------

activity = activity.rename(
    columns={
        "restaurant": "restaurant_count",
        "office": "office_count",
        "mall": "mall_count",
        "hotel": "hotel_count",
    }
)


# ------------------------------------------------------------
# Total POIs
# ------------------------------------------------------------

activity["total_poi_count"] = (
    activity["restaurant_count"]
    + activity["office_count"]
    + activity["mall_count"]
    + activity["hotel_count"]
)


# ------------------------------------------------------------
# Save
# ------------------------------------------------------------

activity.to_csv(
    OUTPUT_FILE,
    index=False
)


print("\nSaved:")
print(OUTPUT_FILE)

print("\nSpatial units with POIs:")
print(len(activity))