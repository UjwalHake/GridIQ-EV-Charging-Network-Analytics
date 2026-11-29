"""Load and validate Pune spatial units, PCMC border context, and equal-area hex grid."""

import math
from pathlib import Path
import geopandas as gpd
import pandas as pd
from shapely.geometry import Polygon

from .config import (
    EXPECTED_PUNE_WARD_COUNT,
    HEX_MIN_COVERAGE_FRAC,
    HEX_RADIUS_M,
    PCMC_BOUNDARY_FILE,
    PROJECTED_CRS,
    PUNE_2017_BOUNDARY_FILE,
    PUNE_BOUNDARY_FILE,
    WGS84_CRS,
)


def _attach_projected_metrics(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Compute UTM Zone 43N area_sqkm and WGS84 centroids from geometry."""
    gdf_proj = gdf.to_crs(PROJECTED_CRS)
    out = gdf.copy()
    out["area_sqkm"] = (gdf_proj.geometry.area / 1_000_000.0).round(4)

    centroids_wgs84 = gdf_proj.geometry.centroid.to_crs(WGS84_CRS)
    out["centroid_lat"] = centroids_wgs84.y.round(6)
    out["centroid_lon"] = centroids_wgs84.x.round(6)
    return out


def load_pune_wards(boundary_path: Path = PUNE_BOUNDARY_FILE) -> gpd.GeoDataFrame:
    """
    Load the 2022 PMC electoral ward polygons, validate geometry, assign stable
    ward-number-based IDs ('W01'..'W58'), and compute projected area and centroids.
    """
    gdf = gpd.read_file(boundary_path)
    if gdf.empty:
        raise ValueError(f"No features loaded from {boundary_path}")

    gdf = gdf.set_crs(WGS84_CRS) if gdf.crs is None else gdf.to_crs(WGS84_CRS)
    if "wardnum" not in gdf.columns:
        raise ValueError(f"Expected 'wardnum' column in {boundary_path}")

    gdf = gdf.copy()
    gdf["ward_num"] = gdf["wardnum"].astype(int)
    gdf["ward_name"] = gdf["Name2"].astype(str).str.strip()
    gdf["spatial_unit_id"] = gdf["ward_num"].map(lambda n: f"W{n:02d}")
    gdf["area"] = "Pune"

    if gdf["spatial_unit_id"].duplicated().any():
        dupes = gdf.loc[gdf["spatial_unit_id"].duplicated(), "spatial_unit_id"].tolist()
        raise ValueError(f"Duplicate spatial_unit_id values: {dupes}")

    if not gdf.geometry.is_valid.all():
        invalid_ids = gdf.loc[~gdf.geometry.is_valid, "spatial_unit_id"].tolist()
        raise ValueError(f"Invalid geometries detected in wards: {invalid_ids}")

    gdf = gdf.sort_values("ward_num").reset_index(drop=True)
    gdf = _attach_projected_metrics(gdf)

    keep_cols = [
        "spatial_unit_id",
        "ward_num",
        "ward_name",
        "area",
        "centroid_lat",
        "centroid_lon",
        "area_sqkm",
        "geometry",
    ]
    return gdf[keep_cols]


def load_pune_2017_wards(boundary_path: Path = PUNE_2017_BOUNDARY_FILE) -> gpd.GeoDataFrame:
    """Load legacy 2017 15 Pune admin wards strictly for before/after comparison."""
    gdf = gpd.read_file(boundary_path)
    gdf = gdf.set_crs(WGS84_CRS) if gdf.crs is None else gdf.to_crs(WGS84_CRS)
    gdf = gdf.copy()
    gdf["ward_name"] = gdf["name"].astype(str).str.strip()
    gdf["ward_num"] = gdf["ward_name"].str.extract(r"(\d+)").astype(int)[0]
    gdf["spatial_unit_id"] = gdf["ward_num"].map(lambda n: f"PUNE_{n:02d}")
    gdf["area"] = "Pune"
    gdf = gdf.sort_values("ward_num").reset_index(drop=True)
    gdf = _attach_projected_metrics(gdf)
    return gdf[
        [
            "spatial_unit_id",
            "ward_num",
            "ward_name",
            "area",
            "centroid_lat",
            "centroid_lon",
            "area_sqkm",
            "geometry",
        ]
    ]


def load_pcmc_border_context(boundary_path: Path = PCMC_BOUNDARY_FILE) -> gpd.GeoDataFrame:
    """
    Load PCMC ward polygons strictly for out-of-Pune border-context lookup.
    PCMC units are never scored or ranked.
    """
    gdf = gpd.read_file(boundary_path)
    return gdf.set_crs(WGS84_CRS) if gdf.crs is None else gdf.to_crs(WGS84_CRS)


def build_hex_grid(
    wards_gdf: gpd.GeoDataFrame,
    radius_m: float = HEX_RADIUS_M,
    min_coverage_frac: float = HEX_MIN_COVERAGE_FRAC,
) -> gpd.GeoDataFrame:
    """
    Construct a regular equal-area hexagonal grid (~1.20 sq km per cell) clipped
    to the 2022 Pune boundary for alternative unit-of-analysis robustness testing.
    """
    wards_proj = wards_gdf[["spatial_unit_id", "ward_name", "geometry"]].to_crs(PROJECTED_CRS)
    pune_union = wards_proj.geometry.union_all()
    minx, miny, maxx, maxy = pune_union.bounds

    dx = 1.5 * radius_m
    dy = math.sqrt(3.0) * radius_m
    full_hex_area = (3.0 * math.sqrt(3.0) / 2.0) * (radius_m**2)

    cells = []
    col = 0
    x = minx - radius_m
    while x <= maxx + radius_m:
        y = miny - radius_m + ((dy / 2.0) if (col % 2 == 1) else 0.0)
        while y <= maxy + radius_m:
            verts = [
                (
                    x + radius_m * math.cos(math.radians(60 * k)),
                    y + radius_m * math.sin(math.radians(60 * k)),
                )
                for k in range(6)
            ]
            poly = Polygon(verts)
            clipped = poly.intersection(pune_union)
            if not clipped.is_empty and clipped.area >= min_coverage_frac * full_hex_area:
                cells.append(
                    {
                        "grid_col": col,
                        "center_x": round(x, 2),
                        "center_y": round(y, 2),
                        "geometry": clipped,
                    }
                )
            y += dy
        x += dx
        col += 1

    hex_proj = gpd.GeoDataFrame(cells, geometry="geometry", crs=PROJECTED_CRS)
    hex_proj = hex_proj.sort_values(["center_x", "center_y"]).reset_index(drop=True)
    hex_proj["spatial_unit_id"] = [f"H{i:03d}" for i in range(1, len(hex_proj) + 1)]
    hex_proj["ward_num"] = range(1, len(hex_proj) + 1)

    # Map each hex centroid to its parent Pune electoral ward for readable reporting
    centroids_proj = gpd.GeoDataFrame(
        {"spatial_unit_id": hex_proj["spatial_unit_id"], "geometry": hex_proj.geometry.centroid},
        crs=PROJECTED_CRS,
    )
    parent_join = gpd.sjoin(
        centroids_proj,
        wards_proj.rename(columns={"spatial_unit_id": "parent_ward_id", "ward_name": "parent_ward_name"}),
        how="left",
        predicate="within",
    ).drop_duplicates("spatial_unit_id")

    hex_proj = hex_proj.merge(
        parent_join[["spatial_unit_id", "parent_ward_id", "parent_ward_name"]],
        on="spatial_unit_id",
        how="left",
    )
    hex_proj["parent_ward_id"] = hex_proj["parent_ward_id"].fillna("EDGE")
    hex_proj["parent_ward_name"] = hex_proj["parent_ward_name"].fillna("Pune Border")
    hex_proj["ward_name"] = (
        hex_proj["parent_ward_name"] + " [" + hex_proj["parent_ward_id"] + "]"
    )
    hex_proj["area"] = "Pune"

    hex_wgs84 = hex_proj.to_crs(WGS84_CRS)
    hex_wgs84 = _attach_projected_metrics(hex_wgs84)
    return hex_wgs84[
        [
            "spatial_unit_id",
            "ward_num",
            "ward_name",
            "parent_ward_id",
            "area",
            "centroid_lat",
            "centroid_lon",
            "area_sqkm",
            "geometry",
        ]
    ]


def build_spatial_units_table(wards_gdf: gpd.GeoDataFrame) -> pd.DataFrame:
    """Return a clean tabular spatial units DataFrame without polygon geometry."""
    cols = [
        "spatial_unit_id",
        "ward_num",
        "ward_name",
        "centroid_lat",
        "centroid_lon",
        "area_sqkm",
    ]
    return pd.DataFrame(wards_gdf[cols]).sort_values("ward_num").reset_index(drop=True)


def validate_ward_count(wards_gdf: gpd.GeoDataFrame, expected: int = EXPECTED_PUNE_WARD_COUNT) -> None:
    """Assert expected number of Pune spatial units."""
    if len(wards_gdf) != expected:
        raise ValueError(f"Expected {expected} Pune wards, got {len(wards_gdf)}")
