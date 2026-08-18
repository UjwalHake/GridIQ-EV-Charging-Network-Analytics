import geopandas as gpd
import pandas as pd
from pathlib import Path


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
# Load
# ------------------------------------------------------------

pune = gpd.read_file(PUNE_FILE).to_crs("EPSG:4326")
pcmc = gpd.read_file(PCMC_FILE).to_crs("EPSG:4326")

pois = pd.read_csv(POI_FILE)

poi_gdf = gpd.GeoDataFrame(
    pois,
    geometry=gpd.points_from_xy(
        pois["longitude"],
        pois["latitude"]
    ),
    crs="EPSG:4326"
)


# ------------------------------------------------------------
# Combined study boundary
# ------------------------------------------------------------

study_polygon = (
    pune.geometry.union_all()
    .union(pcmc.geometry.union_all())
)


# ------------------------------------------------------------
# Identify outside POIs
# ------------------------------------------------------------

outside = poi_gdf[
    ~poi_gdf.geometry.within(study_polygon)
].copy()


# ------------------------------------------------------------
# Summary
# ------------------------------------------------------------

print("\n" + "=" * 60)
print("GRIDIQ — OUTSIDE POI DIAGNOSTIC")
print("=" * 60)

print(f"Outside POIs: {len(outside)}")

print("\nBy category:")

print(
    outside["category"]
    .value_counts()
)


print("\nCoordinate ranges:")

print(
    "Latitude:",
    outside["latitude"].min(),
    "to",
    outside["latitude"].max()
)

print(
    "Longitude:",
    outside["longitude"].min(),
    "to",
    outside["longitude"].max()
)


# ------------------------------------------------------------
# Distance to study boundary
# ------------------------------------------------------------

# Use projected CRS for distance measurement
study_projected = gpd.GeoSeries(
    [study_polygon],
    crs="EPSG:4326"
).to_crs("EPSG:32643").iloc[0]

outside_projected = outside.to_crs("EPSG:32643")

outside["distance_to_boundary_m"] = (
    outside_projected.geometry.distance(
        study_projected.boundary
    )
)


print("\nDistance from study boundary:")

print(
    outside["distance_to_boundary_m"].describe()
)


# ------------------------------------------------------------
# Near-boundary classification
# ------------------------------------------------------------

for distance in [500, 1000, 2000, 5000]:

    count = (
        outside["distance_to_boundary_m"] <= distance
    ).sum()

    print(
        f"Within {distance/1000:g} km of boundary: "
        f"{count}"
    )


# ------------------------------------------------------------
# Save diagnostic file
# ------------------------------------------------------------

OUTPUT_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "Processed"
    / "outside_pois_diagnostic.csv"
)

outside.drop(
    columns="geometry"
).to_csv(
    OUTPUT_FILE,
    index=False
)


print("\nSaved:")
print(OUTPUT_FILE)