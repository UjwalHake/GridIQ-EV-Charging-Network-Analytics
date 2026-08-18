import geopandas as gpd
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


for name, filepath in [
    ("PUNE", PUNE_FILE),
    ("PCMC", PCMC_FILE)
]:

    print("\n" + "=" * 70)
    print(name)
    print("=" * 70)

    gdf = gpd.read_file(filepath)

    print("Features:", len(gdf))
    print("CRS:", gdf.crs)

    print("\nColumns:")
    print(list(gdf.columns))

    print("\nFirst records:")

    print(
        gdf.drop(columns="geometry")
        .head(10)
        .to_string(index=False)
    )

    print("\nGeometry types:")
    print(gdf.geometry.geom_type.value_counts())

    print("\nValidity:")
    print(gdf.geometry.is_valid.value_counts())

    print("\nBounds:")
    print(gdf.total_bounds)