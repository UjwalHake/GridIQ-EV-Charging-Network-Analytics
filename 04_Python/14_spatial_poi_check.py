import geopandas as gpd
import pandas as pd
from pathlib import Path


# ============================================================
# GRIDIQ — SPATIAL POI VALIDATION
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


# ------------------------------------------------------------
# Load boundary data
# ------------------------------------------------------------

print("\nLoading boundaries...")

pune = gpd.read_file(PUNE_FILE)
pcmc = gpd.read_file(PCMC_FILE)

print(f"Pune polygons: {len(pune)}")
print(f"PCMC polygons: {len(pcmc)}")


# ------------------------------------------------------------
# Load POIs
# ------------------------------------------------------------

print("\nLoading POIs...")

pois = pd.read_csv(POI_FILE)

print(f"POIs: {len(pois)}")


# ------------------------------------------------------------
# Create POI GeoDataFrame
# ------------------------------------------------------------

poi_gdf = gpd.GeoDataFrame(
    pois,
    geometry=gpd.points_from_xy(
        pois["longitude"],
        pois["latitude"]
    ),
    crs="EPSG:4326"
)


# ------------------------------------------------------------
# Check CRS
# ------------------------------------------------------------

print("\nCRS check:")
print("Pune:", pune.crs)
print("PCMC:", pcmc.crs)
print("POIs:", poi_gdf.crs)


# ------------------------------------------------------------
# Standardize CRS
# ------------------------------------------------------------

pune = pune.to_crs("EPSG:4326")
pcmc = pcmc.to_crs("EPSG:4326")


# ------------------------------------------------------------
# Create combined study boundary
# ------------------------------------------------------------

study_boundary = gpd.GeoDataFrame(
    geometry=[
        pune.geometry.union_all(),
        pcmc.geometry.union_all()
    ],
    crs="EPSG:4326"
)

study_polygon = study_boundary.geometry.union_all()


# ------------------------------------------------------------
# Check POIs inside overall study area
# ------------------------------------------------------------

poi_gdf["inside_study_area"] = (
    poi_gdf.geometry.within(study_polygon)
)


inside_count = poi_gdf["inside_study_area"].sum()
outside_count = len(poi_gdf) - inside_count


print("\n" + "=" * 60)
print("STUDY AREA VALIDATION")
print("=" * 60)

print(f"Total POIs:       {len(poi_gdf)}")
print(f"Inside boundary:  {inside_count}")
print(f"Outside boundary: {outside_count}")


# ------------------------------------------------------------
# Assign Pune / PCMC
# ------------------------------------------------------------

pune_union = pune.geometry.union_all()
pcmc_union = pcmc.geometry.union_all()


def assign_area(point):

    if point.within(pune_union):
        return "Pune"

    if point.within(pcmc_union):
        return "PCMC"

    return "Outside"


poi_gdf["area"] = poi_gdf.geometry.apply(assign_area)


print("\nArea assignment:")

print(
    poi_gdf["area"]
    .value_counts()
)


# ------------------------------------------------------------
# Category × Area
# ------------------------------------------------------------

print("\nCategory by area:")

category_area = pd.crosstab(
    poi_gdf["category"],
    poi_gdf["area"]
)

print(category_area)


# ------------------------------------------------------------
# Save validation output
# ------------------------------------------------------------

OUTPUT_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "Processed"
    / "pois_spatial_validation.csv"
)


output = poi_gdf.drop(
    columns=["geometry"]
)

output.to_csv(
    OUTPUT_FILE,
    index=False
)


print("\nSaved validation file:")
print(OUTPUT_FILE)