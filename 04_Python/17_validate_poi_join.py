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
# Load boundaries
# ------------------------------------------------------------

pune = gpd.read_file(PUNE_FILE)
pcmc = gpd.read_file(PCMC_FILE)

pune["area"] = "Pune"
pcmc["area"] = "PCMC"

pune["spatial_unit_id"] = [
    f"PUNE_{i:02d}" for i in range(1, len(pune) + 1)
]

pcmc["spatial_unit_id"] = [
    f"PCMC_{i:02d}" for i in range(1, len(pcmc) + 1)
]

boundaries = pd.concat(
    [pune, pcmc],
    ignore_index=True
)

boundaries = gpd.GeoDataFrame(
    boundaries,
    geometry="geometry",
    crs=pune.crs
).to_crs("EPSG:4326")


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
# Check multiple assignments
# ------------------------------------------------------------

assignment_counts = (
    joined
    .groupby(["osm_type", "osm_id"])
    .size()
)

multiple_assignments = assignment_counts[
    assignment_counts > 1
]


print("\n" + "=" * 60)
print("GRIDIQ — SPATIAL JOIN INTEGRITY CHECK")
print("=" * 60)

print(f"Original POIs:       {len(poi_gdf)}")
print(f"Joined rows:         {len(joined)}")
print(f"Unique joined POIs:  {joined[['osm_type', 'osm_id']].drop_duplicates().shape[0]}")

print(
    "\nPOIs assigned to multiple spatial units:",
    len(multiple_assignments)
)


if len(multiple_assignments) > 0:

    print("\nMultiple assignments:")

    duplicated_ids = (
        joined[
            joined.set_index(["osm_type", "osm_id"]).index.isin(
                multiple_assignments.index
            )
        ]
        [
            [
                "osm_type",
                "osm_id",
                "name",
                "category",
                "spatial_unit_id",
                "area"
            ]
        ]
    )

    print(duplicated_ids.to_string(index=False))


# ------------------------------------------------------------
# Check boundary validity
# ------------------------------------------------------------

print("\nBoundary validity:")

print(
    "Pune invalid geometries:",
    (~pune.geometry.is_valid).sum()
)

print(
    "PCMC invalid geometries:",
    (~pcmc.geometry.is_valid).sum()
)


# ------------------------------------------------------------
# Check overlapping polygons
# ------------------------------------------------------------

print("\nChecking polygon overlaps...")

overlap_count = 0

for i in range(len(boundaries)):

    for j in range(i + 1, len(boundaries)):

        if boundaries.geometry.iloc[i].intersects(
            boundaries.geometry.iloc[j]
        ):

            intersection = (
                boundaries.geometry.iloc[i]
                .intersection(
                    boundaries.geometry.iloc[j]
                )
            )

            # Ignore normal shared boundaries with zero area
            if not intersection.is_empty and intersection.area > 1e-12:

                overlap_count += 1

                if overlap_count <= 10:

                    print(
                        "Overlap:",
                        boundaries.spatial_unit_id.iloc[i],
                        "<->",
                        boundaries.spatial_unit_id.iloc[j]
                    )


print(
    "\nPolygon pairs with area overlap:",
    overlap_count
)


# ------------------------------------------------------------
# Identify POIs that were inside earlier but not now
# ------------------------------------------------------------

combined_boundary = (
    pune.geometry.union_all()
    .union(pcmc.geometry.union_all())
)

inside_union = poi_gdf.geometry.within(
    combined_boundary
)

joined_unique_ids = set(
    zip(
        joined["osm_type"],
        joined["osm_id"]
    )
)

union_inside_ids = set(
    zip(
        poi_gdf.loc[
            inside_union,
            "osm_type"
        ],
        poi_gdf.loc[
            inside_union,
            "osm_id"
        ]
    )
)

difference = union_inside_ids - joined_unique_ids

print(
    "\nInside combined boundary but not joined:",
    len(difference)
)

if difference:

    print("\nThese POIs need investigation:")

    print(
        poi_gdf[
            poi_gdf.apply(
                lambda row:
                    (row["osm_type"], row["osm_id"])
                    in difference,
                axis=1
            )
        ][
            [
                "osm_type",
                "osm_id",
                "name",
                "category",
                "latitude",
                "longitude"
            ]
        ].to_string(index=False)
    )