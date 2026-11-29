"""Data-driven area report cards and top-5 shortlist generation (Phase 2)."""

import pandas as pd


def _derive_recommendation_type(row: pd.Series) -> str:
    """Derive recommendation tier strictly from computed rank, supply, and stability."""
    rank = int(row["rank"])
    fast_count = int(row["fast_dc_station_count"])
    mc_top10_pct = float(row["mc_top10_pct"])
    catchment_kw = float(row["catchment_fast_kw"])

    if rank <= 5 and catchment_kw == 0 and mc_top10_pct >= 80.0:
        return "Top-5 Priority (Unserved Catchment, High Weight Stability)"
    if rank <= 5 and catchment_kw == 0:
        return "Top-5 Screening Candidate (Unserved Catchment, Weight-Sensitive)"
    if rank <= 5:
        return "Top-5 High-Activity Ward — Verify Utilisation First"
    if fast_count > 0 or catchment_kw > 0:
        return "Served / Catchment-Covered Ward (>=50 kW) — Verify Utilisation"
    return "Evaluated Ward (Unserved >=50 kW Catchment)"


def _derive_why_line(row: pd.Series) -> str:
    """Generate a plain-English rationale directly from density, access, and catchment metrics."""
    poi_total = (
        int(row["office_count"])
        + int(row["mall_count"])
        + int(row["hotel_count"])
        + int(row["food_bev_count"])
    )
    office_n = int(row["office_count"])
    mall_n = int(row["mall_count"])
    office_lbl = "office" if office_n == 1 else "offices"
    mall_lbl = "mall" if mall_n == 1 else "malls"

    catchment_kw = float(row["catchment_fast_kw"])
    osm_n = int(row["osm_car_station_count"])
    supply_note = (
        "0 verified >=50 kW stations within 3 km catchment"
        if catchment_kw == 0
        else f"{catchment_kw:.1f} kW weighted >=50 kW supply within 3 km catchment"
    )
    if osm_n > 0:
        supply_note += f" (OSM also maps {osm_n} car station(s) without verified kW)"

    return (
        f"Rank #{int(row['rank'])}/58 (score {row['opportunity_score']:.1f}/100, "
        f"area {row['area_sqkm']:.2f} sq km): "
        f"{poi_total} commercial POIs ({row['commercial_density']:.2f}/sq km weighted; "
        f"{office_n} {office_lbl}, {mall_n} {mall_lbl}), "
        f"{row['road_density_km_per_sqkm']:.2f} weighted road km/sq km, and {supply_note}."
    )


def _derive_verification_line(row: pd.Series) -> str:
    """Generate actionable site verification steps from ward evidence."""
    checks = []
    if (
        int(row["fast_dc_station_count"]) > 0
        or int(row["all_dc_station_count"]) > 0
        or int(row["osm_car_station_count"]) > 0
        or float(row["catchment_fast_kw"]) > 0
    ):
        checks.append(
            "audit power ratings, uptime, and queue demand at nearby OCM/OSM stations"
        )
    if float(row["mc_top10_pct"]) < 80.0 and int(row["rank"]) <= 10:
        checks.append(
            f"confirm business priority (sensitive to weights: MC rank {int(row['mc_best_rank'])}–{int(row['mc_worst_rank'])})"
        )
    if int(row["mall_count"]) + int(row["office_count"]) > 0:
        checks.append("confirm commercial parking leases and MSEDCL transformer headroom")
    else:
        checks.append("verify arterial pull-off space, land access, and MSEDCL grid capacity")
    return "Verify on site: " + "; ".join(checks) + "."


def build_recommendations(
    scores_df: pd.DataFrame,
    sensitivity_summary_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Build client-ready shortlist and area report cards for all 58 Pune wards
    combining density metrics, catchment supply, and Monte Carlo robustness.
    """
    sens_cols = [
        "spatial_unit_id",
        "scenarios_tested",
        "mc_runs",
        "mc_avg_rank",
        "mc_best_rank",
        "mc_worst_rank",
        "rank_spread",
        "mc_top5_pct",
        "mc_top10_pct",
        "wide_top10_pct",
        "hex_top10_hits",
        "hex_top20_hits",
        "hex_best_rank",
    ]
    merged = scores_df.merge(
        sensitivity_summary_df[sens_cols],
        on="spatial_unit_id",
        how="left",
    ).sort_values(["rank", "spatial_unit_id"]).reset_index(drop=True)

    merged["priority_rank"] = merged["rank"]
    merged["business_priority"] = merged["rank"]
    merged["zone_name"] = merged["ward_name"]
    merged["is_top5"] = merged["rank"] <= 5
    merged["average_rank"] = merged["mc_avg_rank"]
    merged["best_rank"] = merged["mc_best_rank"]
    merged["worst_rank"] = merged["mc_worst_rank"]
    merged["top10_stability_pct"] = merged["mc_top10_pct"]

    merged["recommendation_type"] = merged.apply(_derive_recommendation_type, axis=1)
    merged["robustness_status"] = merged.apply(
        lambda r: (
            f"MC rank {int(r['mc_best_rank'])}–{int(r['mc_worst_rank'])} "
            f"({r['mc_top5_pct']:.1f}% top-5, {r['mc_top10_pct']:.1f}% top-10 across "
            f"{int(r['mc_runs'])} runs); {int(r['hex_top10_hits'])} hex top-10 hit(s)"
        ),
        axis=1,
    )
    merged["business_rationale"] = merged.apply(_derive_why_line, axis=1)
    merged["site_verification"] = merged.apply(_derive_verification_line, axis=1)

    cols = [
        "priority_rank",
        "business_priority",
        "spatial_unit_id",
        "ward_num",
        "area",
        "zone_name",
        "area_sqkm",
        "opportunity_score",
        "commercial_score",
        "accessibility_score",
        "supply_gap_score",
        "commercial_density",
        "road_density_km_per_sqkm",
        "catchment_fast_kw",
        "catchment_all_car_kw",
        "fast_dc_station_count",
        "all_dc_station_count",
        "osm_car_station_count",
        "dc_station_count",
        "commercial_raw",
        "accessibility_raw",
        "pct_norm_rank",
        "decorr_rank",
        "enriched_supply_rank",
        "mc_avg_rank",
        "mc_best_rank",
        "mc_worst_rank",
        "mc_top5_pct",
        "mc_top10_pct",
        "wide_top10_pct",
        "hex_top10_hits",
        "hex_best_rank",
        "average_rank",
        "best_rank",
        "worst_rank",
        "top10_stability_pct",
        "is_top5",
        "recommendation_type",
        "robustness_status",
        "business_rationale",
        "site_verification",
    ]
    return pd.DataFrame(merged[cols])
