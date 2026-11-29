"""Spatial charger assignment, density scoring, road-length intersection, and catchment supply."""

import numpy as np
import geopandas as gpd
import pandas as pd

from .config import (
    FACTOR_WEIGHTS,
    FAST_CHARGER_MIN_KW,
    FOOD_BEVERAGE_CATEGORIES,
    OSM_MATCH_DEDUP_M,
    OSM_UNVERIFIED_CAR_PROXY_KW,
    POI_CATEGORY_WEIGHTS,
    PROJECTED_CRS,
    SUPPLY_CATCHMENT_KM,
    WGS84_CRS,
)


def min_max_scale(series: pd.Series) -> pd.Series:
    """Scale a numeric Series linearly to [0, 100]; return 50.0 when constant."""
    minimum = series.min()
    maximum = series.max()
    if maximum == minimum:
        return pd.Series(50.0, index=series.index, dtype=float)
    return ((series - minimum) / (maximum - minimum)) * 100.0


def percentile_scale(series: pd.Series) -> pd.Series:
    """Scale values by empirical percentile rank into (0, 100]."""
    return series.rank(method="average", pct=True) * 100.0


def deduplicate_ocm_stations(chargers_df: pd.DataFrame) -> pd.DataFrame:
    """Collapse OCM connector rows to one record per station keeping max power_kw."""
    if chargers_df.empty:
        return chargers_df.copy()
    df = (
        chargers_df.sort_values(["station_id", "power_kw"], ascending=[True, False])
        .drop_duplicates(subset=["station_id"], keep="first")
        .reset_index(drop=True)
    )
    df["source"] = "OCM"
    df["access"] = df.get("usage_type", pd.Series("Public", index=df.index))
    df["is_two_wheeler_or_private"] = False
    return df


def assign_chargers_enriched(
    ocm_df: pd.DataFrame,
    osm_df: pd.DataFrame,
    wards_gdf: gpd.GeoDataFrame,
    pcmc_gdf: gpd.GeoDataFrame,
    fast_min_kw: float = FAST_CHARGER_MIN_KW,
    catchment_km: float = SUPPLY_CATCHMENT_KM,
    dedup_m: float = OSM_MATCH_DEDUP_M,
) -> pd.DataFrame:
    """
    Combine Open Charge Map DC stations with deduplicated OSM public car
    charging stations (>150 m from any OCM point, excluding 2-wheeler/private
    records). Assign Pune ward IDs and mark PCMC stations within the 3 km
    catchment buffer as 'PCMC_BORDER_CATCHMENT'.
    """
    ocm_unique = deduplicate_ocm_stations(ocm_df)
    ocm_gdf = gpd.GeoDataFrame(
        ocm_unique,
        geometry=gpd.points_from_xy(ocm_unique["longitude"], ocm_unique["latitude"]),
        crs=WGS84_CRS,
    ).to_crs(PROJECTED_CRS)

    osm_car = osm_df[~osm_df["is_two_wheeler_or_private"]].copy()
    osm_gdf = gpd.GeoDataFrame(
        osm_car,
        geometry=gpd.points_from_xy(osm_car["longitude"], osm_car["latitude"]),
        crs=WGS84_CRS,
    ).to_crs(PROJECTED_CRS)

    # Keep OSM stations that do not duplicate an existing OCM record
    keep_osm_mask = [
        ocm_gdf.geometry.distance(geom).min() > dedup_m for geom in osm_gdf.geometry
    ]
    osm_unique = osm_gdf.loc[keep_osm_mask].copy()

    combined = pd.concat(
        [
            ocm_gdf[
                ["station_id", "station_name", "latitude", "longitude", "power_kw", "operator", "source", "geometry"]
            ],
            osm_unique[
                ["station_id", "station_name", "latitude", "longitude", "power_kw", "operator", "source", "geometry"]
            ],
        ],
        ignore_index=True,
    )
    combined = gpd.GeoDataFrame(combined, geometry="geometry", crs=PROJECTED_CRS)
    combined["is_fast_charger"] = combined["power_kw"] >= fast_min_kw
    combined["car_proxy_kw"] = combined["power_kw"].where(
        combined["power_kw"] > 0, OSM_UNVERIFIED_CAR_PROXY_KW
    )

    wards_proj = wards_gdf[["spatial_unit_id", "geometry"]].to_crs(PROJECTED_CRS)
    pcmc_proj = pcmc_gdf[["geometry"]].to_crs(PROJECTED_CRS)
    pune_union = wards_proj.geometry.union_all()
    pcmc_union = pcmc_proj.geometry.union_all()

    joined = gpd.sjoin(combined, wards_proj, how="left", predicate="within")
    joined = joined.drop_duplicates(subset=["station_id"], keep="first").reset_index(drop=True)

    dist_to_pune_m = joined.geometry.distance(pune_union).round(1)
    nearest_ward_ids = [
        wards_proj.loc[wards_proj.geometry.distance(geom).idxmin(), "spatial_unit_id"]
        for geom in joined.geometry
    ]
    in_pcmc = joined.geometry.within(pcmc_union)
    catchment_m = catchment_km * 1000.0

    assigned_ids = []
    scope_statuses = []
    for idx, row in joined.iterrows():
        ward_id = row["spatial_unit_id"]
        if pd.notna(ward_id):
            assigned_ids.append(str(ward_id))
            scope_statuses.append("INSIDE_PUNE")
        elif bool(in_pcmc.loc[idx]) and float(dist_to_pune_m.loc[idx]) <= catchment_m:
            assigned_ids.append("PCMC_BORDER_CATCHMENT")
            scope_statuses.append("PCMC_BORDER_CATCHMENT")
        elif bool(in_pcmc.loc[idx]):
            assigned_ids.append("PCMC_OUTSIDE_BUFFER")
            scope_statuses.append("PCMC_OUTSIDE_BUFFER")
        else:
            assigned_ids.append("OUT_OF_SCOPE")
            scope_statuses.append("OUT_OF_SCOPE")

    result = pd.DataFrame(
        {
            "station_id": joined["station_id"],
            "station_name": joined["station_name"],
            "source": joined["source"],
            "latitude": joined["latitude"],
            "longitude": joined["longitude"],
            "power_kw": joined["power_kw"],
            "car_proxy_kw": joined["car_proxy_kw"],
            "is_fast_charger": joined["is_fast_charger"],
            "operator": joined["operator"],
            "spatial_unit_id": assigned_ids,
            "scope_status": scope_statuses,
            "dist_to_pune_m": dist_to_pune_m,
            "nearest_pune_ward_id": nearest_ward_ids,
        }
    )
    return result.sort_values(["scope_status", "source", "station_id"]).reset_index(drop=True)


def compute_opportunity_scores(
    units_gdf: gpd.GeoDataFrame,
    pois_df: pd.DataFrame,
    roads_gdf: gpd.GeoDataFrame,
    chargers_assigned_df: pd.DataFrame,
    factor_weights: dict[str, float] = FACTOR_WEIGHTS,
    catchment_km: float = SUPPLY_CATCHMENT_KM,
) -> tuple[pd.DataFrame, dict[str, float]]:
    """
    Score spatial units using density-normalised commercial POI activity,
    clipped road-length density (weighted km per sq km), and a 3 km distance-decay
    kW-weighted fast-charger supply catchment including PCMC border stations.
    Works identically on electoral wards, 2017 admin wards, or equal-area hexagons.
    """
    weight_sum = sum(factor_weights.values())
    if abs(weight_sum - 1.0) > 1e-6:
        raise ValueError(f"Factor weights must sum to 1.0, got {weight_sum}")

    units_proj = units_gdf.to_crs(PROJECTED_CRS).copy()
    units_proj["area_sqkm"] = (units_proj.geometry.area / 1_000_000.0).round(4)

    # 1. Commercial POI density (per sq km)
    poi_gdf = gpd.GeoDataFrame(
        pois_df,
        geometry=gpd.points_from_xy(pois_df["longitude"], pois_df["latitude"]),
        crs=WGS84_CRS,
    ).to_crs(PROJECTED_CRS)

    poi_join = gpd.sjoin(
        poi_gdf,
        units_proj[["spatial_unit_id", "geometry"]],
        how="inner",
        predicate="within",
    ).drop_duplicates(subset=["osm_type", "osm_id"])

    poi_counts = (
        poi_join.groupby(["spatial_unit_id", "category"])
        .size()
        .unstack(fill_value=0)
        .reset_index()
    )
    for cat in ("restaurant", "cafe", "fast_food", "office", "mall", "hotel"):
        if cat not in poi_counts.columns:
            poi_counts[cat] = 0
        poi_counts = poi_counts.rename(columns={cat: f"{cat}_count"})

    units_proj = units_proj.merge(poi_counts, on="spatial_unit_id", how="left")
    for col in (
        "restaurant_count",
        "cafe_count",
        "fast_food_count",
        "office_count",
        "mall_count",
        "hotel_count",
    ):
        units_proj[col] = units_proj[col].fillna(0).astype(int)

    units_proj["food_bev_count"] = sum(
        units_proj[f"{cat}_count"] for cat in FOOD_BEVERAGE_CATEGORIES
    )
    units_proj["commercial_raw"] = (
        units_proj["office_count"] * POI_CATEGORY_WEIGHTS["office"]
        + units_proj["mall_count"] * POI_CATEGORY_WEIGHTS["mall"]
        + units_proj["hotel_count"] * POI_CATEGORY_WEIGHTS["hotel"]
        + units_proj["food_bev_count"] * POI_CATEGORY_WEIGHTS["food_beverage"]
    ).round(4)
    units_proj["commercial_density"] = (
        units_proj["commercial_raw"] / units_proj["area_sqkm"]
    ).round(4)

    # 2. Road accessibility: intersected LineString length (km * class weight) / area_sqkm
    roads_proj = roads_gdf[["osm_id", "weight", "geometry"]].to_crs(PROJECTED_CRS)
    roads_clipped = gpd.overlay(
        roads_proj,
        units_proj[["spatial_unit_id", "geometry"]],
        how="intersection",
        keep_geom_type=False,
    )
    roads_clipped["length_km"] = roads_clipped.geometry.length / 1000.0
    roads_clipped["weighted_km"] = roads_clipped["length_km"] * roads_clipped["weight"]

    road_agg = (
        roads_clipped.groupby("spatial_unit_id", as_index=False)
        .agg(road_length_km=("length_km", "sum"), accessibility_raw=("weighted_km", "sum"))
    )
    units_proj = units_proj.merge(road_agg, on="spatial_unit_id", how="left")
    units_proj["road_length_km"] = units_proj["road_length_km"].fillna(0.0).round(4)
    units_proj["accessibility_raw"] = units_proj["accessibility_raw"].fillna(0.0).round(4)
    units_proj["road_density_km_per_sqkm"] = (
        units_proj["accessibility_raw"] / units_proj["area_sqkm"]
    ).round(4)

    # 3. Supply catchment (3 km linear distance decay) + inside-unit charger counts
    chg_gdf = gpd.GeoDataFrame(
        chargers_assigned_df,
        geometry=gpd.points_from_xy(
            chargers_assigned_df["longitude"], chargers_assigned_df["latitude"]
        ),
        crs=WGS84_CRS,
    ).to_crs(PROJECTED_CRS)

    in_unit_join = gpd.sjoin(
        chg_gdf,
        units_proj[["spatial_unit_id", "geometry"]].rename(
            columns={"spatial_unit_id": "unit_id"}
        ),
        how="inner",
        predicate="within",
    ).drop_duplicates(subset=["station_id", "unit_id"])

    fast_in_unit = (
        in_unit_join[in_unit_join["is_fast_charger"]]
        .groupby("unit_id")
        .agg(
            fast_dc_station_count=("station_id", "nunique"),
            fast_dc_total_kw=("power_kw", "sum"),
        )
        .reset_index()
        .rename(columns={"unit_id": "spatial_unit_id"})
    )
    ocm_all_in_unit = (
        in_unit_join[in_unit_join["source"] == "OCM"]
        .groupby("unit_id")["station_id"]
        .nunique()
        .rename("all_dc_station_count")
        .reset_index()
        .rename(columns={"unit_id": "spatial_unit_id"})
    )
    osm_in_unit = (
        in_unit_join[in_unit_join["source"] == "OSM"]
        .groupby("unit_id")["station_id"]
        .nunique()
        .rename("osm_car_station_count")
        .reset_index()
        .rename(columns={"unit_id": "spatial_unit_id"})
    )

    units_proj = (
        units_proj.merge(fast_in_unit, on="spatial_unit_id", how="left")
        .merge(ocm_all_in_unit, on="spatial_unit_id", how="left")
        .merge(osm_in_unit, on="spatial_unit_id", how="left")
    )
    units_proj["fast_dc_station_count"] = units_proj["fast_dc_station_count"].fillna(0).astype(int)
    units_proj["fast_dc_total_kw"] = units_proj["fast_dc_total_kw"].fillna(0.0)
    units_proj["all_dc_station_count"] = units_proj["all_dc_station_count"].fillna(0).astype(int)
    units_proj["osm_car_station_count"] = units_proj["osm_car_station_count"].fillna(0).astype(int)
    units_proj["dc_station_count"] = units_proj["fast_dc_station_count"]

    radius_m = catchment_km * 1000.0
    centroids = units_proj.geometry.centroid
    fast_pool = chg_gdf[chg_gdf["is_fast_charger"]]

    catchment_fast_kw = []
    catchment_all_car_kw = []
    for c_pt in centroids:
        fast_val = sum(
            float(st["power_kw"]) * (1.0 - c_pt.distance(st.geometry) / radius_m)
            for _, st in fast_pool.iterrows()
            if c_pt.distance(st.geometry) <= radius_m
        )
        all_val = sum(
            float(st["car_proxy_kw"]) * (1.0 - c_pt.distance(st.geometry) / radius_m)
            for _, st in chg_gdf.iterrows()
            if c_pt.distance(st.geometry) <= radius_m
        )
        catchment_fast_kw.append(round(fast_val, 4))
        catchment_all_car_kw.append(round(all_val, 4))

    units_proj["catchment_fast_kw"] = catchment_fast_kw
    units_proj["catchment_all_car_kw"] = catchment_all_car_kw

    # 4. Scaled driver scores [0, 100]
    units_proj["commercial_score"] = min_max_scale(units_proj["commercial_density"]).round(4)
    units_proj["accessibility_score"] = min_max_scale(
        units_proj["road_density_km_per_sqkm"]
    ).round(4)
    units_proj["supply_gap_score"] = (
        100.0 - min_max_scale(units_proj["catchment_fast_kw"])
    ).round(4)

    units_proj["opportunity_score"] = (
        units_proj["commercial_score"] * factor_weights["commercial"]
        + units_proj["accessibility_score"] * factor_weights["accessibility"]
        + units_proj["supply_gap_score"] * factor_weights["supply_gap"]
    ).round(4)

    # 5. Alternative normalisation & correlation sensitivity columns
    pct_comm = percentile_scale(units_proj["commercial_density"])
    pct_acc = percentile_scale(units_proj["road_density_km_per_sqkm"])
    pct_gap = 100.0 - percentile_scale(units_proj["catchment_fast_kw"])
    units_proj["pct_norm_score"] = (
        pct_comm * factor_weights["commercial"]
        + pct_acc * factor_weights["accessibility"]
        + pct_gap * factor_weights["supply_gap"]
    ).round(4)

    # Orthogonalised road score: OLS residual of accessibility_score on commercial_score
    if units_proj["commercial_score"].std() > 0:
        slope, intercept = np.polyfit(
            units_proj["commercial_score"], units_proj["accessibility_score"], 1
        )
        acc_resid = units_proj["accessibility_score"] - (
            slope * units_proj["commercial_score"] + intercept
        )
        units_proj["accessibility_decorr_score"] = min_max_scale(acc_resid).round(4)
    else:
        units_proj["accessibility_decorr_score"] = units_proj["accessibility_score"]

    units_proj["decorr_score"] = (
        units_proj["commercial_score"] * factor_weights["commercial"]
        + units_proj["accessibility_decorr_score"] * factor_weights["accessibility"]
        + units_proj["supply_gap_score"] * factor_weights["supply_gap"]
    ).round(4)

    enriched_gap = (100.0 - min_max_scale(units_proj["catchment_all_car_kw"])).round(4)
    units_proj["enriched_supply_score"] = (
        units_proj["commercial_score"] * factor_weights["commercial"]
        + units_proj["accessibility_score"] * factor_weights["accessibility"]
        + enriched_gap * factor_weights["supply_gap"]
    ).round(4)

    # Ranks
    units_proj = units_proj.sort_values(
        ["opportunity_score", "spatial_unit_id"], ascending=[False, True]
    ).reset_index(drop=True)
    units_proj["rank"] = units_proj.index + 1

    for score_col, rank_col in (
        ("pct_norm_score", "pct_norm_rank"),
        ("decorr_score", "decorr_rank"),
        ("enriched_supply_score", "enriched_supply_rank"),
    ):
        tmp = units_proj.sort_values(
            [score_col, "spatial_unit_id"], ascending=[False, True]
        ).reset_index(drop=True)
        rank_map = {sid: idx + 1 for idx, sid in enumerate(tmp["spatial_unit_id"])}
        units_proj[rank_col] = units_proj["spatial_unit_id"].map(rank_map)

    output_cols = [
        "rank",
        "spatial_unit_id",
        "ward_num",
        "ward_name",
        "area",
        "area_sqkm",
        "centroid_lat",
        "centroid_lon",
        "restaurant_count",
        "cafe_count",
        "fast_food_count",
        "food_bev_count",
        "office_count",
        "mall_count",
        "hotel_count",
        "commercial_raw",
        "commercial_density",
        "road_length_km",
        "accessibility_raw",
        "road_density_km_per_sqkm",
        "fast_dc_station_count",
        "fast_dc_total_kw",
        "all_dc_station_count",
        "osm_car_station_count",
        "dc_station_count",
        "catchment_fast_kw",
        "catchment_all_car_kw",
        "commercial_score",
        "accessibility_score",
        "accessibility_decorr_score",
        "supply_gap_score",
        "opportunity_score",
        "pct_norm_score",
        "pct_norm_rank",
        "decorr_score",
        "decorr_rank",
        "enriched_supply_score",
        "enriched_supply_rank",
    ]
    if "parent_ward_id" in units_proj.columns:
        output_cols.insert(4, "parent_ward_id")

    scores_df = pd.DataFrame(units_proj[output_cols])

    diagnostics = {
        "ward_count": int(len(scores_df)),
        "pois_total": int(len(pois_df.drop_duplicates(subset=["osm_type", "osm_id"]))),
        "pois_inside_units": int(len(poi_join)),
        "pois_outside_units": int(
            len(pois_df.drop_duplicates(subset=["osm_type", "osm_id"])) - len(poi_join)
        ),
        "fast_chargers_inside_pune": int(scores_df["fast_dc_station_count"].sum()),
        "osm_car_chargers_inside_pune": int(scores_df["osm_car_station_count"].sum()),
        "wards_in_fast_catchment": int((scores_df["catchment_fast_kw"] > 0).sum()),
        "wards_in_enriched_catchment": int((scores_df["catchment_all_car_kw"] > 0).sum()),
        "comm_access_corr": round(
            float(scores_df["commercial_score"].corr(scores_df["accessibility_score"])), 4
        ),
        "score_area_corr": round(
            float(scores_df["opportunity_score"].corr(scores_df["area_sqkm"])), 4
        ),
    }
    return scores_df, diagnostics


def compute_phase1_raw_baseline(
    wards_gdf: gpd.GeoDataFrame,
    pois_df: pd.DataFrame,
    roads_gdf: gpd.GeoDataFrame,
    ocm_assigned_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Recompute the Phase 1 raw-count baseline (core POIs without cafes/fast_food,
    road midpoint counts, OCM-only >=50 kW ward counts) strictly for before/after
    comparison reporting.
    """
    units = wards_gdf.copy()
    core_pois = pois_df[~pois_df["category"].isin(["cafe", "fast_food"])].copy()
    poi_gdf = gpd.GeoDataFrame(
        core_pois,
        geometry=gpd.points_from_xy(core_pois["longitude"], core_pois["latitude"]),
        crs=WGS84_CRS,
    )
    poi_join = gpd.sjoin(
        poi_gdf, units[["spatial_unit_id", "geometry"]], how="inner", predicate="within"
    ).drop_duplicates(subset=["osm_type", "osm_id"])
    poi_counts = (
        poi_join.groupby(["spatial_unit_id", "category"]).size().unstack(fill_value=0).reset_index()
    )
    units = units.merge(poi_counts, on="spatial_unit_id", how="left")
    for c in ("restaurant", "office", "mall", "hotel"):
        if c not in units.columns:
            units[c] = 0
        units[c] = units[c].fillna(0)
    units["phase1_commercial_raw"] = (
        units["office"] * 0.30
        + units["mall"] * 0.30
        + units["hotel"] * 0.20
        + units["restaurant"] * 0.20
    )

    road_mid = roads_gdf.to_crs(PROJECTED_CRS).copy()
    road_mid["geometry"] = road_mid.geometry.interpolate(0.5, normalized=True)
    road_mid = road_mid.to_crs(WGS84_CRS)
    road_join = gpd.sjoin(
        road_mid[["osm_id", "weight", "geometry"]],
        units[["spatial_unit_id", "geometry"]],
        how="inner",
        predicate="within",
    ).drop_duplicates(subset=["osm_id", "spatial_unit_id"])
    acc = road_join.groupby("spatial_unit_id")["weight"].sum().rename("phase1_acc_raw").reset_index()
    units = units.merge(acc, on="spatial_unit_id", how="left")
    units["phase1_acc_raw"] = units["phase1_acc_raw"].fillna(0.0)

    ocm_fast = ocm_assigned_df[
        (ocm_assigned_df["source"] == "OCM")
        & (ocm_assigned_df["scope_status"] == "INSIDE_PUNE")
        & (ocm_assigned_df["is_fast_charger"])
    ]
    fc = (
        ocm_fast.groupby("spatial_unit_id")["station_id"]
        .nunique()
        .rename("phase1_fast_count")
        .reset_index()
    )
    units = units.merge(fc, on="spatial_unit_id", how="left")
    units["phase1_fast_count"] = units["phase1_fast_count"].fillna(0)

    units["phase1_score"] = (
        min_max_scale(units["phase1_commercial_raw"]) * FACTOR_WEIGHTS["commercial"]
        + min_max_scale(units["phase1_acc_raw"]) * FACTOR_WEIGHTS["accessibility"]
        + (100.0 - min_max_scale(units["phase1_fast_count"])) * FACTOR_WEIGHTS["supply_gap"]
    ).round(4)

    units = units.sort_values(["phase1_score", "spatial_unit_id"], ascending=[False, True]).reset_index(
        drop=True
    )
    units["phase1_rank"] = units.index + 1
    return pd.DataFrame(units[["spatial_unit_id", "ward_name", "phase1_rank", "phase1_score"]])


def _place_word(n: int) -> str:
    return "place" if abs(n) == 1 else "places"


def _explain_rank_change(row: pd.Series) -> str:
    """Produce a plain-English, data-backed reason for Phase 1 -> Phase 2 rank shift."""
    p1 = int(row["phase1_rank"])
    p2 = int(row["phase2_rank"])
    delta = p1 - p2
    pw = _place_word(delta)
    if float(row["catchment_fast_kw"]) > 0 and delta < -2:
        return (
            f"Dropped {abs(delta)} {pw} because 3 km catchment captures "
            f"{row['catchment_fast_kw']:.1f} kW of nearby >=50 kW supply "
            f"(plus {int(row['osm_car_station_count'])} OSM car station(s) in ward)."
        )
    if float(row["area_sqkm"]) < 6.0 and delta > 0:
        return (
            f"Rose +{delta} {pw} after normalising by compact ward area "
            f"({row['area_sqkm']:.2f} sq km) and measuring clipped road length per sq km."
        )
    if float(row["area_sqkm"]) >= 12.0 and delta < 0:
        return (
            f"Dropped {abs(delta)} {pw} once raw counts were divided by large ward area "
            f"({row['area_sqkm']:.2f} sq km)."
        )
    if delta == 0:
        return "Unchanged rank between raw Phase 1 baseline and density-normalised Phase 2."
    if delta > 0:
        return f"Rose +{delta} {pw} under density normalisation and expanded cafe/fast-food POIs."
    return f"Dropped {abs(delta)} {pw} after density normalisation and road-length weighting."


def build_phase_comparison(
    phase1_df: pd.DataFrame,
    phase2_df: pd.DataFrame,
    legacy_2017_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Build a side-by-side table showing how shortlists change from Phase 1 (raw)
    to Phase 2 (density + road length + catchment) alongside 2017 legacy admin wards.
    """
    comp = phase2_df[
        [
            "rank",
            "spatial_unit_id",
            "ward_name",
            "area_sqkm",
            "opportunity_score",
            "commercial_density",
            "road_density_km_per_sqkm",
            "catchment_fast_kw",
            "osm_car_station_count",
            "pct_norm_rank",
            "decorr_rank",
            "enriched_supply_rank",
        ]
    ].rename(columns={"rank": "phase2_rank", "opportunity_score": "phase2_score"})

    comp = comp.merge(
        phase1_df[["spatial_unit_id", "phase1_rank", "phase1_score"]],
        on="spatial_unit_id",
        how="left",
    )
    comp["rank_delta_p1_to_p2"] = comp["phase1_rank"] - comp["phase2_rank"]
    comp["rank_change_reason"] = comp.apply(_explain_rank_change, axis=1)

    # Record 2017 15-ward top-5 context in metadata column for top 5 rows
    top5_2017 = "; ".join(
        f"#{int(r['rank'])} {r['ward_name']}"
        for _, r in legacy_2017_df.sort_values("rank").head(5).iterrows()
    )
    comp["legacy_2017_top5_reference"] = top5_2017
    return comp.sort_values("phase2_rank").reset_index(drop=True)
